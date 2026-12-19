from django.contrib import admin

from .models import BackupRun, DatabaseInstance


@admin.register(DatabaseInstance)
class DatabaseInstanceAdmin(admin.ModelAdmin):
    list_display = [
        "client_name",
        "name",
        "environment",
        "expected_interval_hours",
        "api_token_active",
        "created_by",
    ]
    list_filter = ["environment"]
    search_fields = ["client_name", "name"]
    # O hash do token não aparece nem no admin: não serve para nada aqui.
    exclude = ["api_token_hash"]
    readonly_fields = ["api_token_created_at", "api_token_last_used_at"]

    @admin.display(boolean=True, description="Token API ativo")
    def api_token_active(self, obj):
        return obj.has_api_token


@admin.register(BackupRun)
class BackupRunAdmin(admin.ModelAdmin):
    list_display = ["database", "executed_at", "status", "origin", "size_mb", "registered_by"]
    list_filter = ["status", "origin"]
    search_fields = ["database__client_name", "database__name", "notes"]
    readonly_fields = ["idempotency_key", "request_fingerprint"]
