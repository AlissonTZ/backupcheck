"""Testes da feature 002 — API, token por banco e idempotência.

Cada classe corresponde a uma user story da spec
(specs/002-registro-automatico-api/spec.md).
"""

import json
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from backups.models import BackupRun, DatabaseInstance

User = get_user_model()
API_URL = "/api/runs/"


@pytest.fixture
def tecnico(db):
    return User.objects.create_user(username="tecnico", password="senha-teste-123")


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
        environment="production",
        expected_interval_hours=24,
        created_by=tecnico,
    )


@pytest.fixture
def token(database):
    return database.generate_api_token()


def post_run(client, token=None, payload=None, idempotency_key=None):
    headers = {}
    if token:
        headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    if idempotency_key:
        headers["HTTP_IDEMPOTENCY_KEY"] = idempotency_key
    return client.post(
        API_URL,
        data=json.dumps({"status": "success"} if payload is None else payload),
        content_type="application/json",
        **headers,
    )


@pytest.mark.django_db
class TestRegistroAutomatico:
    """User Story 1 — script avisa o painel."""

    def test_sucesso_cria_execucao_automatica(self, client, database, token):
        response = post_run(
            client,
            token,
            {"status": "success", "size_mb": 842.10, "notes": "backup noturno"},
        )
        assert response.status_code == 201
        run = BackupRun.objects.get()
        assert run.origin == BackupRun.Origin.AUTOMATIC
        assert run.registered_by is None
        assert run.size_mb == Decimal("842.10")
        assert database.situation == DatabaseInstance.Situation.OK
        assert response.json()["situation"] == "ok"

    def test_falha_marca_banco_como_falha(self, client, database, token):
        response = post_run(client, token, {"status": "failure"})
        assert response.status_code == 201
        assert database.situation == DatabaseInstance.Situation.FAILURE

    def test_size_bytes_e_convertido_para_mb(self, client, database, token):
        post_run(client, token, {"status": "success", "size_bytes": 104857600})
        assert BackupRun.objects.get().size_mb == Decimal("100.00")

    def test_executed_at_informado_e_respeitado(self, client, database, token):
        executed_at = timezone.now() - timedelta(hours=30)
        post_run(
            client,
            token,
            {"status": "success", "executed_at": executed_at.isoformat()},
        )
        run = BackupRun.objects.get()
        assert abs((run.executed_at - executed_at).total_seconds()) < 1
        # Sucesso de 30h atrás com periodicidade de 24h = atrasado.
        assert database.situation == DatabaseInstance.Situation.OVERDUE

    def test_ultimo_uso_do_token_e_registrado(self, client, database, token):
        assert database.api_token_last_used_at is None
        post_run(client, token)
        database.refresh_from_db()
        assert database.api_token_last_used_at is not None

    @pytest.mark.parametrize(
        "payload",
        [
            {"status": "ok"},  # status inválido
            {},  # sem status
            {"status": "success", "size_mb": -1},  # tamanho negativo
            {
                "status": "success",
                "executed_at": (timezone.now() + timedelta(days=1)).isoformat(),
            },  # futuro
            {"status": "success", "executed_at": "ontem"},  # data inválida
        ],
    )
    def test_payload_invalido_retorna_400(self, client, database, token, payload):
        response = post_run(client, token, payload)
        assert response.status_code == 400
        assert BackupRun.objects.count() == 0

    def test_json_invalido_retorna_400(self, client, database, token):
        response = client.post(
            API_URL,
            data="isso nao e json",
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        assert response.status_code == 400

    def test_get_nao_e_permitido(self, client, database, token):
        response = client.get(API_URL, HTTP_AUTHORIZATION=f"Bearer {token}")
        assert response.status_code == 405


@pytest.mark.django_db
class TestTokenPorBanco:
    """User Story 2 — token gerado/revogado pelo admin, só o hash salvo."""

    def test_sem_token_retorna_401(self, client, database):
        response = post_run(client, token=None)
        assert response.status_code == 401
        assert BackupRun.objects.count() == 0

    def test_token_invalido_retorna_401_generico(self, client, database, token):
        response = post_run(client, token="bc_token-errado")
        assert response.status_code == 401
        assert "Clínica" not in response.content.decode()

    def test_token_de_outro_banco_registra_no_banco_certo(
        self, client, tecnico, database, token
    ):
        outro = DatabaseInstance.objects.create(
            client_name="Padaria Sol",
            name="vendas",
            environment="production",
            expected_interval_hours=24,
            created_by=tecnico,
        )
        outro_token = outro.generate_api_token()
        post_run(client, outro_token)
        run = BackupRun.objects.get()
        assert run.database == outro

    def test_so_o_hash_fica_salvo(self, database, token):
        database.refresh_from_db()
        assert database.api_token_hash != token
        assert token not in database.api_token_hash
        assert len(database.api_token_hash) == 64  # SHA-256 em hexadecimal

    def test_revogar_invalida_o_token(self, client, database, token):
        database.revoke_api_token()
        response = post_run(client, token)
        assert response.status_code == 401
        assert BackupRun.objects.count() == 0

    def test_gerar_de_novo_invalida_o_anterior(self, client, database, token):
        novo_token = database.generate_api_token()
        assert post_run(client, token).status_code == 401
        assert post_run(client, novo_token).status_code == 201

    def test_admin_gera_token_e_ve_uma_unica_vez(self, client, admin, database):
        client.force_login(admin)
        response = client.post(
            reverse("backups:token_generate", kwargs={"pk": database.pk})
        )
        assert response.status_code == 302
        detail = client.get(database.get_absolute_url())
        content = detail.content.decode()
        assert "bc_" in content  # token exibido nesta tela
        # Recarregar a página não mostra o token de novo.
        detail_again = client.get(database.get_absolute_url())
        assert "Copie agora" not in detail_again.content.decode()

    def test_tecnico_comum_nao_gera_nem_revoga_token(
        self, client, tecnico, database, token
    ):
        client.force_login(tecnico)
        generate = client.post(
            reverse("backups:token_generate", kwargs={"pk": database.pk})
        )
        revoke = client.post(
            reverse("backups:token_revoke", kwargs={"pk": database.pk})
        )
        assert generate.status_code == 403
        assert revoke.status_code == 403
        database.refresh_from_db()
        assert database.has_api_token


@pytest.mark.django_db
class TestIdempotencia:
    """User Story 3 — reenvio não duplica."""

    def test_reenvio_com_mesma_chave_nao_duplica(self, client, database, token):
        payload = {"status": "success", "size_mb": 100}
        first = post_run(client, token, payload, idempotency_key="srv-2026-12-19")
        second = post_run(client, token, payload, idempotency_key="srv-2026-12-19")
        assert first.status_code == 201
        assert second.status_code == 200
        assert second.json()["duplicated"] is True
        assert second.json()["id"] == first.json()["id"]
        assert BackupRun.objects.count() == 1

    def test_mesma_chave_com_dados_diferentes_retorna_409(
        self, client, database, token
    ):
        post_run(client, token, {"status": "success"}, idempotency_key="chave-1")
        response = post_run(
            client, token, {"status": "failure"}, idempotency_key="chave-1"
        )
        assert response.status_code == 409
        assert BackupRun.objects.count() == 1

    def test_sem_chave_cada_envio_cria_um_registro(self, client, database, token):
        post_run(client, token)
        post_run(client, token)
        assert BackupRun.objects.count() == 2

    def test_chave_igual_em_bancos_diferentes_nao_conflita(
        self, client, tecnico, database, token
    ):
        outro = DatabaseInstance.objects.create(
            client_name="Padaria Sol",
            name="vendas",
            environment="production",
            expected_interval_hours=24,
            created_by=tecnico,
        )
        outro_token = outro.generate_api_token()
        assert post_run(client, token, idempotency_key="mesma").status_code == 201
        assert post_run(client, outro_token, idempotency_key="mesma").status_code == 201
        assert BackupRun.objects.count() == 2
