"""API de registro automático de backups (feature 002).

Um único endpoint, sem framework de API: quem chama é um script, não um
navegador. Por isso a autenticação é por token Bearer (sem sessão) e a
view é csrf_exempt — CSRF protege formulários de usuário logado, e aqui
não existe login.

Contrato:
    POST /api/runs/
    Authorization: Bearer <token-do-banco>
    Idempotency-Key: <chave-unica-do-envio>        (opcional, recomendado)
    Content-Type: application/json

    {
      "status": "success" | "failure",   (obrigatório)
      "executed_at": "2026-12-19T02:00:00-03:00",  (opcional)
      "size_mb": 842.10,                  (opcional; ou "size_bytes")
      "notes": "backup noturno"           (opcional)
    }

Respostas: 201 criado · 200 reenvio idempotente · 400 dados inválidos
           401 token inválido · 409 chave reusada com dados diferentes
"""

import hashlib
import json
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import BackupRun, DatabaseInstance


def _error(message, status):
    return JsonResponse({"error": message}, status=status)


def _parse_payload(request):
    """Lê e valida o JSON, devolvendo (dados_limpos, erro)."""
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, _error("Corpo da requisição não é um JSON válido.", 400)
    if not isinstance(payload, dict):
        return None, _error("O JSON deve ser um objeto.", 400)

    status = payload.get("status")
    if status not in BackupRun.Status.values:
        return None, _error("Campo 'status' deve ser 'success' ou 'failure'.", 400)

    executed_at = timezone.now()
    raw_executed_at = payload.get("executed_at")
    if raw_executed_at:
        executed_at = parse_datetime(str(raw_executed_at))
        if executed_at is None:
            return None, _error("Campo 'executed_at' não é uma data/hora válida.", 400)
        if timezone.is_naive(executed_at):
            executed_at = timezone.make_aware(executed_at)

    size_mb = None
    try:
        if payload.get("size_mb") is not None:
            size_mb = Decimal(str(payload["size_mb"]))
        elif payload.get("size_bytes") is not None:
            size_mb = (Decimal(str(payload["size_bytes"])) / Decimal(1024 * 1024)).quantize(
                Decimal("0.01")
            )
    except InvalidOperation:
        return None, _error("Tamanho do arquivo inválido.", 400)

    notes = str(payload.get("notes") or "")[:2000]

    data = {
        "status": status,
        "executed_at": executed_at,
        "size_mb": size_mb,
        "notes": notes,
        # Para o fingerprint: se o script não informou a data, ela não
        # pode entrar no resumo — senão cada reenvio pareceria diferente,
        # porque o servidor geraria um "agora" novo a cada tentativa.
        "_executed_at_provided": bool(raw_executed_at),
    }
    return data, None


def _fingerprint(data):
    """Resumo do payload para detectar chave reusada com dados diferentes."""
    canonical = json.dumps(
        {
            "status": data["status"],
            "executed_at": (
                data["executed_at"].isoformat() if data["_executed_at_provided"] else None
            ),
            "size_mb": str(data["size_mb"]) if data["size_mb"] is not None else None,
            "notes": data["notes"],
        },
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def _serialize(run, duplicated=False):
    return {
        "id": run.pk,
        "database": str(run.database),
        "status": run.status,
        "origin": run.origin,
        "executed_at": run.executed_at.isoformat(),
        "situation": run.database.situation,
        "duplicated": duplicated,
    }


@csrf_exempt
@require_POST
def create_run(request):
    auth = request.headers.get("Authorization", "")
    token = auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""
    database = DatabaseInstance.authenticate_api_token(token)
    if database is None:
        # Mensagem genérica de propósito: não revelamos se o banco existe.
        return _error("Token inválido ou revogado.", 401)

    data, error = _parse_payload(request)
    if error is not None:
        return error

    idempotency_key = request.headers.get("Idempotency-Key", "").strip()[:200]
    fingerprint = _fingerprint(data) if idempotency_key else ""

    if idempotency_key:
        existing = BackupRun.objects.filter(
            database=database, idempotency_key=idempotency_key
        ).first()
        if existing is not None:
            if existing.request_fingerprint != fingerprint:
                return _error(
                    "Idempotency-Key já usada com dados diferentes.", 409
                )
            return JsonResponse(_serialize(existing, duplicated=True), status=200)

    data.pop("_executed_at_provided")
    run = BackupRun(
        database=database,
        origin=BackupRun.Origin.AUTOMATIC,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        registered_by=None,
        **data,
    )
    try:
        run.full_clean(exclude=["database", "registered_by", "updated_by"])
    except ValidationError as exc:
        messages = [msg for msgs in exc.message_dict.values() for msg in msgs]
        return _error(" ".join(messages), 400)

    try:
        with transaction.atomic():
            run.save()
    except IntegrityError:
        # Dois reenvios simultâneos: a constraint única barrou o segundo.
        existing = BackupRun.objects.get(
            database=database, idempotency_key=idempotency_key
        )
        if existing.request_fingerprint != fingerprint:
            return _error("Idempotency-Key já usada com dados diferentes.", 409)
        return JsonResponse(_serialize(existing, duplicated=True), status=200)

    database.api_token_last_used_at = timezone.now()
    database.save(update_fields=["api_token_last_used_at", "updated_at"])

    return JsonResponse(_serialize(run), status=201)
