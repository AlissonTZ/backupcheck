"""Testes das regras de negócio — cenários vindos da spec (FR-002 a FR-005)."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from backups.models import BackupRun, DatabaseInstance

User = get_user_model()
Situation = DatabaseInstance.Situation


@pytest.fixture
def user(db):
    return User.objects.create_user(username="tecnico", password="senha-teste-123")


@pytest.fixture
def database(user):
    return DatabaseInstance.objects.create(
        client_name="Clínica Vida",
        name="producao",
        environment=DatabaseInstance.Environment.PRODUCTION,
        expected_interval_hours=24,
        created_by=user,
    )


def make_run(database, user, hours_ago, status=BackupRun.Status.SUCCESS):
    return BackupRun.objects.create(
        database=database,
        executed_at=timezone.now() - timedelta(hours=hours_ago),
        status=status,
        registered_by=user,
    )


@pytest.mark.django_db
class TestSituation:
    def test_sem_registro(self, database):
        assert database.situation == Situation.NO_RECORD

    def test_em_dia(self, database, user):
        make_run(database, user, hours_ago=2)
        assert database.situation == Situation.OK

    def test_atrasado_quando_ultimo_sucesso_passa_da_periodicidade(self, database, user):
        make_run(database, user, hours_ago=30)
        assert database.situation == Situation.OVERDUE

    def test_falha_tem_prioridade_sobre_sucesso_recente(self, database, user):
        make_run(database, user, hours_ago=5, status=BackupRun.Status.SUCCESS)
        make_run(database, user, hours_ago=1, status=BackupRun.Status.FAILURE)
        assert database.situation == Situation.FAILURE

    def test_sucesso_depois_da_falha_volta_para_em_dia(self, database, user):
        make_run(database, user, hours_ago=5, status=BackupRun.Status.FAILURE)
        make_run(database, user, hours_ago=1, status=BackupRun.Status.SUCCESS)
        assert database.situation == Situation.OK

    def test_exatamente_no_limite_ainda_esta_em_dia(self, database, user):
        run = make_run(database, user, hours_ago=24)
        assert database.get_situation(now=run.executed_at + timedelta(hours=24)) == Situation.OK


@pytest.mark.django_db
class TestValidation:
    def test_periodicidade_zero_e_recusada(self, user):
        database = DatabaseInstance(
            client_name="Cliente",
            name="banco",
            expected_interval_hours=0,
            created_by=user,
        )
        with pytest.raises(ValidationError):
            database.full_clean()

    def test_duplicidade_cliente_nome_ambiente_e_recusada(self, database, user):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                DatabaseInstance.objects.create(
                    client_name="clínica vida",  # caixa diferente também duplica
                    name="PRODUCAO",
                    environment=DatabaseInstance.Environment.PRODUCTION,
                    expected_interval_hours=24,
                    created_by=user,
                )

    def test_mesmo_banco_em_outro_ambiente_e_permitido(self, database, user):
        DatabaseInstance.objects.create(
            client_name="Clínica Vida",
            name="producao",
            environment=DatabaseInstance.Environment.STAGING,
            expected_interval_hours=72,
            created_by=user,
        )
        assert DatabaseInstance.objects.count() == 2

    def test_execucao_no_futuro_e_recusada(self, database, user):
        run = BackupRun(
            database=database,
            executed_at=timezone.now() + timedelta(hours=1),
            status=BackupRun.Status.SUCCESS,
            registered_by=user,
        )
        with pytest.raises(ValidationError):
            run.full_clean()

    def test_tamanho_negativo_e_recusado(self, database, user):
        run = BackupRun(
            database=database,
            executed_at=timezone.now(),
            status=BackupRun.Status.SUCCESS,
            size_mb=-10,
            registered_by=user,
        )
        with pytest.raises(ValidationError):
            run.full_clean()
