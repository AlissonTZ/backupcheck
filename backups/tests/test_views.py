"""Testes das views — autenticação, cadastro, registro, filtros e permissões."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from backups.models import BackupRun, DatabaseInstance

User = get_user_model()


@pytest.fixture
def tecnico(db):
    return User.objects.create_user(username="tecnico", password="senha-teste-123")


@pytest.fixture
def outro_tecnico(db):
    return User.objects.create_user(username="outro", password="senha-teste-123")


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="admin", password="senha-teste-123", is_staff=True
    )


@pytest.fixture
def database(tecnico):
    return DatabaseInstance.objects.create(
        client_name="Clínica Vida",
        name="producao",
        environment=DatabaseInstance.Environment.PRODUCTION,
        expected_interval_hours=24,
        created_by=tecnico,
    )


@pytest.mark.django_db
class TestAutenticacao:
    @pytest.mark.parametrize(
        "url_name,kwargs",
        [
            ("backups:dashboard", {}),
            ("backups:database_create", {}),
        ],
    )
    def test_visitante_e_redirecionado_para_login(self, client, url_name, kwargs):
        response = client.get(reverse(url_name, kwargs=kwargs))
        assert response.status_code == 302
        assert "/entrar/" in response.url

    def test_detalhe_exige_login(self, client, database):
        response = client.get(database.get_absolute_url())
        assert response.status_code == 302


@pytest.mark.django_db
class TestCadastroERegistro:
    def test_cadastrar_banco(self, client, tecnico):
        client.force_login(tecnico)
        response = client.post(
            reverse("backups:database_create"),
            {
                "client_name": "Padaria Sol",
                "name": "vendas",
                "environment": "production",
                "expected_interval_hours": 24,
            },
        )
        assert response.status_code == 302
        created = DatabaseInstance.objects.get(client_name="Padaria Sol")
        assert created.created_by == tecnico
        assert created.situation == DatabaseInstance.Situation.NO_RECORD

    def test_cadastro_duplicado_mostra_erro(self, client, tecnico, database):
        client.force_login(tecnico)
        response = client.post(
            reverse("backups:database_create"),
            {
                "client_name": "clínica vida",
                "name": "producao",
                "environment": "production",
                "expected_interval_hours": 24,
            },
        )
        assert response.status_code == 200
        assert "Já existe um banco" in response.content.decode()
        assert DatabaseInstance.objects.count() == 1

    def test_registrar_backup(self, client, tecnico, database):
        client.force_login(tecnico)
        executed_at = timezone.localtime() - timedelta(hours=1)
        response = client.post(
            reverse("backups:run_create", kwargs={"database_pk": database.pk}),
            {
                "executed_at": executed_at.strftime("%Y-%m-%dT%H:%M"),
                "status": "success",
                "size_mb": "512.50",
                "notes": "Backup noturno OK",
            },
        )
        assert response.status_code == 302
        run = BackupRun.objects.get()
        assert run.registered_by == tecnico
        assert database.situation == DatabaseInstance.Situation.OK

    def test_registrar_backup_no_futuro_e_recusado(self, client, tecnico, database):
        client.force_login(tecnico)
        future = timezone.localtime() + timedelta(days=1)
        response = client.post(
            reverse("backups:run_create", kwargs={"database_pk": database.pk}),
            {
                "executed_at": future.strftime("%Y-%m-%dT%H:%M"),
                "status": "success",
                "size_mb": "",
                "notes": "",
            },
        )
        assert response.status_code == 200
        assert BackupRun.objects.count() == 0


@pytest.mark.django_db
class TestPainelEFiltros:
    @pytest.fixture(autouse=True)
    def setup_databases(self, tecnico, database):
        # database: sem registro. Atrasado e em dia entram abaixo.
        overdue = DatabaseInstance.objects.create(
            client_name="Transportadora Sul",
            name="frota",
            environment="production",
            expected_interval_hours=24,
            created_by=tecnico,
        )
        BackupRun.objects.create(
            database=overdue,
            executed_at=timezone.now() - timedelta(hours=50),
            status="success",
            registered_by=tecnico,
        )
        ok = DatabaseInstance.objects.create(
            client_name="Padaria Sol",
            name="vendas",
            environment="production",
            expected_interval_hours=24,
            created_by=tecnico,
        )
        BackupRun.objects.create(
            database=ok,
            executed_at=timezone.now() - timedelta(hours=2),
            status="success",
            registered_by=tecnico,
        )

    def test_painel_lista_todos(self, client, tecnico):
        client.force_login(tecnico)
        response = client.get(reverse("backups:dashboard"))
        assert response.status_code == 200
        assert len(response.context["databases"]) == 3

    def test_filtro_por_situacao(self, client, tecnico):
        client.force_login(tecnico)
        response = client.get(reverse("backups:dashboard"), {"situacao": "overdue"})
        databases = response.context["databases"]
        assert [db.client_name for db in databases] == ["Transportadora Sul"]

    def test_filtro_por_cliente(self, client, tecnico):
        client.force_login(tecnico)
        response = client.get(reverse("backups:dashboard"), {"cliente": "padaria"})
        databases = response.context["databases"]
        assert [db.client_name for db in databases] == ["Padaria Sol"]

    def test_problemas_aparecem_primeiro(self, client, tecnico):
        client.force_login(tecnico)
        response = client.get(reverse("backups:dashboard"))
        situations = [db.situation for db in response.context["databases"]]
        assert situations == ["overdue", "no_record", "ok"]


@pytest.mark.django_db
class TestPermissoes:
    def test_tecnico_comum_nao_exclui_banco(self, client, tecnico, database):
        client.force_login(tecnico)
        response = client.post(
            reverse("backups:database_delete", kwargs={"pk": database.pk})
        )
        assert response.status_code == 403
        assert DatabaseInstance.objects.exists()

    def test_admin_exclui_banco(self, client, admin, database):
        client.force_login(admin)
        response = client.post(
            reverse("backups:database_delete", kwargs={"pk": database.pk})
        )
        assert response.status_code == 302
        assert not DatabaseInstance.objects.exists()

    def test_autor_corrige_execucao(self, client, tecnico, database):
        run = BackupRun.objects.create(
            database=database,
            executed_at=timezone.now() - timedelta(hours=1),
            status="failure",
            registered_by=tecnico,
        )
        client.force_login(tecnico)
        response = client.post(
            reverse("backups:run_update", kwargs={"pk": run.pk}),
            {
                "executed_at": timezone.localtime(run.executed_at).strftime("%Y-%m-%dT%H:%M"),
                "status": "success",
                "size_mb": "100",
                "notes": "Corrigido: era sucesso",
            },
        )
        assert response.status_code == 302
        run.refresh_from_db()
        assert run.status == "success"
        assert run.updated_by == tecnico

    def test_outro_tecnico_nao_corrige_execucao_alheia(
        self, client, tecnico, outro_tecnico, database
    ):
        run = BackupRun.objects.create(
            database=database,
            executed_at=timezone.now() - timedelta(hours=1),
            status="success",
            registered_by=tecnico,
        )
        client.force_login(outro_tecnico)
        response = client.get(reverse("backups:run_update", kwargs={"pk": run.pk}))
        assert response.status_code == 403
