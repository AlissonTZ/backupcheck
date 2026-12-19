from django import forms
from django.utils import timezone

from .models import BackupRun, DatabaseInstance


class DatabaseInstanceForm(forms.ModelForm):
    class Meta:
        model = DatabaseInstance
        fields = ["client_name", "name", "environment", "expected_interval_hours"]

    def clean_client_name(self):
        return self.cleaned_data["client_name"].strip()

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean(self):
        cleaned = super().clean()
        client = cleaned.get("client_name")
        name = cleaned.get("name")
        environment = cleaned.get("environment")
        if client and name and environment:
            duplicates = DatabaseInstance.objects.filter(
                client_name__iexact=client,
                name__iexact=name,
                environment=environment,
            )
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise forms.ValidationError(
                    "Já existe um banco com esse cliente, nome e ambiente."
                )
        return cleaned


class BackupRunForm(forms.ModelForm):
    executed_at = forms.DateTimeField(
        label="Data e hora da execução",
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"],
    )

    class Meta:
        model = BackupRun
        fields = ["executed_at", "status", "size_mb", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.initial.get("executed_at"):
            self.initial["executed_at"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
