"""Cria dados de demonstração: um banco de cada situação.

Uso:
    python manage.py seed_demo --username <seu-usuario>

Não cria usuário nem senha: use uma conta criada com createsuperuser.
Rodar de novo não duplica os bancos de demonstração.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from backups.models import BackupRun, DatabaseInstance

DEMO = [
    # (cliente, banco, ambiente, periodicidade, [(horas atrás, status, tamanho MB)])
    ("Clínica Vida", "producao", "production", 24, [(3, "success", "842.10")]),
    ("Transportadora Sul", "frota", "production", 24, [(30, "success", "1204.00")]),
    (
        "Escritório Prado",
        "financeiro",
        "production",
        24,
        [(26, "success", "356.75"), (2, "failure", None)],
    ),
    ("Padaria Sol", "vendas", "production", 24, []),
    ("Clínica Vida", "homologacao", "staging", 72, [(10, "success", "210.00")]),
]


class Command(BaseCommand):
    help = "Cria bancos e execuções de demonstração (um de cada situação)."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Usuário autor dos registros.")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options["username"])
        except User.DoesNotExist as exc:
            raise CommandError(
                f"Usuário '{options['username']}' não existe. "
                "Crie antes com: python manage.py createsuperuser"
            ) from exc

        now = timezone.now()
        for client, name, environment, interval, runs in DEMO:
            database, created = DatabaseInstance.objects.get_or_create(
                client_name=client,
                name=name,
                environment=environment,
                defaults={
                    "expected_interval_hours": interval,
                    "created_by": user,
                },
            )
            if created:
                for hours_ago, status, size in runs:
                    BackupRun.objects.create(
                        database=database,
                        executed_at=now - timedelta(hours=hours_ago),
                        status=status,
                        size_mb=Decimal(size) if size else None,
                        notes="Registro de demonstração.",
                        registered_by=user,
                    )
            self.stdout.write(
                f"{'criado ' if created else 'já existia'}: {database} "
                f"[{database.situation_label}]"
            )
        self.stdout.write(self.style.SUCCESS("Demonstração pronta. Abra o painel."))
