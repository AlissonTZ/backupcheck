from django.contrib import admin

from .models import BackupRun, DatabaseInstance


@admin.register(DatabaseInstance)
class DatabaseInstanceAdmin(admin.ModelAdmin):
    list_display = ["client_name", "name", "environment", "expected_interval_hours", "created_by"]
    list_filter = ["environment"]
    search_fields = ["client_name", "name"]


@admin.register(BackupRun)
class BackupRunAdmin(admin.ModelAdmin):
    list_display = ["database", "executed_at", "status", "size_mb", "registered_by"]
    list_filter = ["status"]
    search_fields = ["database__client_name", "database__name", "notes"]
