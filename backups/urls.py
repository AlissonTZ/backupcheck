from django.urls import path

from . import api, views

app_name = "backups"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("bancos/novo/", views.DatabaseCreateView.as_view(), name="database_create"),
    path("bancos/<int:pk>/", views.DatabaseDetailView.as_view(), name="database_detail"),
    path("bancos/<int:pk>/editar/", views.DatabaseUpdateView.as_view(), name="database_update"),
    path("bancos/<int:pk>/excluir/", views.DatabaseDeleteView.as_view(), name="database_delete"),
    path(
        "bancos/<int:database_pk>/registrar-backup/",
        views.BackupRunCreateView.as_view(),
        name="run_create",
    ),
    path("execucoes/<int:pk>/editar/", views.BackupRunUpdateView.as_view(), name="run_update"),
    path("bancos/<int:pk>/token/gerar/", views.ApiTokenGenerateView.as_view(), name="token_generate"),
    path("bancos/<int:pk>/token/revogar/", views.ApiTokenRevokeView.as_view(), name="token_revoke"),
    path("api/runs/", api.create_run, name="api_run_create"),
]
