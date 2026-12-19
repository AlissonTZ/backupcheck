"""Modelos do BackupCheck.

A situação de um banco (em dia, atrasado, falha, sem registro) é sempre
calculada a partir das execuções registradas — nunca salva em campo —
para não ficar desatualizada. Ver specs/001-painel-backups/spec.md (FR-005).
"""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils import timezone


class DatabaseInstance(models.Model):
    class Environment(models.TextChoices):
        PRODUCTION = "production", "Produção"
        STAGING = "staging", "Homologação"

    class Situation(models.TextChoices):
        NO_RECORD = "no_record", "Sem registro"
        FAILURE = "failure", "Falha"
        OVERDUE = "overdue", "Atrasado"
        OK = "ok", "Em dia"

    client_name = models.CharField("cliente", max_length=120)
    name = models.CharField("nome do banco", max_length=120)
    environment = models.CharField(
        "ambiente",
        max_length=20,
        choices=Environment.choices,
        default=Environment.PRODUCTION,
    )
    expected_interval_hours = models.PositiveIntegerField(
        "periodicidade esperada (horas)",
        default=24,
        help_text="De quantas em quantas horas um backup com sucesso é esperado.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="databases_created",
        verbose_name="cadastrado por",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["client_name", "name", "environment"]
        verbose_name = "banco de dados"
        verbose_name_plural = "bancos de dados"
        constraints = [
            models.UniqueConstraint(
                Lower("client_name"),
                Lower("name"),
                "environment",
                name="unique_database_per_client_env",
            ),
            models.CheckConstraint(
                condition=models.Q(expected_interval_hours__gt=0),
                name="expected_interval_positive",
            ),
        ]

    def __str__(self):
        return f"{self.client_name} / {self.name} ({self.get_environment_display()})"

    def get_absolute_url(self):
        return reverse("backups:database_detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        if self.expected_interval_hours is not None and self.expected_interval_hours <= 0:
            raise ValidationError(
                {"expected_interval_hours": "A periodicidade deve ser maior que zero."}
            )

    @property
    def last_run(self):
        """Execução mais recente (usa o prefetch quando disponível)."""
        runs = list(self.runs.all())
        if not runs:
            return None
        return max(runs, key=lambda run: run.executed_at)

    @property
    def last_success(self):
        successes = [r for r in self.runs.all() if r.status == BackupRun.Status.SUCCESS]
        if not successes:
            return None
        return max(successes, key=lambda run: run.executed_at)

    def get_situation(self, now=None):
        """Situação atual, na ordem de prioridade da spec (FR-005)."""
        now = now or timezone.now()
        last = self.last_run
        if last is None:
            return self.Situation.NO_RECORD
        if last.status == BackupRun.Status.FAILURE:
            return self.Situation.FAILURE
        success = self.last_success
        deadline = success.executed_at + timedelta(hours=self.expected_interval_hours)
        if now > deadline:
            return self.Situation.OVERDUE
        return self.Situation.OK

    @property
    def situation(self):
        return self.get_situation()

    @property
    def situation_label(self):
        return self.Situation(self.situation).label


class BackupRun(models.Model):
    class Status(models.TextChoices):
        SUCCESS = "success", "Sucesso"
        FAILURE = "failure", "Falha"

    database = models.ForeignKey(
        DatabaseInstance,
        on_delete=models.CASCADE,
        related_name="runs",
        verbose_name="banco",
    )
    executed_at = models.DateTimeField("data e hora da execução")
    status = models.CharField("status", max_length=10, choices=Status.choices)
    size_mb = models.DecimalField(
        "tamanho do arquivo (MB)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    notes = models.TextField("observação", blank=True)
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="backup_runs_registered",
        verbose_name="registrado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="backup_runs_updated",
        null=True,
        blank=True,
        verbose_name="última alteração por",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-executed_at"]
        verbose_name = "execução de backup"
        verbose_name_plural = "execuções de backup"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(size_mb__isnull=True) | models.Q(size_mb__gte=0),
                name="backup_size_non_negative",
            ),
        ]

    def __str__(self):
        return f"{self.database} — {self.get_status_display()} em {self.executed_at:%d/%m/%Y %H:%M}"

    def clean(self):
        super().clean()
        if self.executed_at and self.executed_at > timezone.now():
            raise ValidationError(
                {"executed_at": "A execução não pode estar no futuro."}
            )
        if self.size_mb is not None and self.size_mb < 0:
            raise ValidationError({"size_mb": "O tamanho não pode ser negativo."})

    def can_be_edited_by(self, user):
        """Autor do registro ou administrador (decisão do /speckit-clarify)."""
        return user.is_staff or user.is_superuser or self.registered_by_id == user.pk
