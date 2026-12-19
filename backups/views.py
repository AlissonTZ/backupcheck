from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import BackupRunForm, DatabaseInstanceForm
from .models import BackupRun, DatabaseInstance


class DashboardView(LoginRequiredMixin, ListView):
    """Painel inicial: todos os bancos, com filtro por cliente e situação."""

    template_name = "backups/dashboard.html"
    context_object_name = "databases"

    def get_queryset(self):
        queryset = DatabaseInstance.objects.prefetch_related(
            Prefetch("runs", queryset=BackupRun.objects.order_by("-executed_at"))
        )
        client = self.request.GET.get("cliente", "").strip()
        if client:
            queryset = queryset.filter(client_name__icontains=client)
        databases = list(queryset)
        situation = self.request.GET.get("situacao", "")
        if situation in DatabaseInstance.Situation.values:
            databases = [db for db in databases if db.situation == situation]
        # Problemas primeiro: falha, atrasado, sem registro, em dia.
        priority = {
            DatabaseInstance.Situation.FAILURE: 0,
            DatabaseInstance.Situation.OVERDUE: 1,
            DatabaseInstance.Situation.NO_RECORD: 2,
            DatabaseInstance.Situation.OK: 3,
        }
        databases.sort(key=lambda db: (priority[db.situation], db.client_name.lower()))
        return databases

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_databases = DatabaseInstance.objects.prefetch_related("runs")
        counts = {value: 0 for value in DatabaseInstance.Situation.values}
        for database in all_databases:
            counts[database.situation] += 1
        context["counts"] = counts
        context["total"] = sum(counts.values())
        context["situations"] = DatabaseInstance.Situation.choices
        context["selected_client"] = self.request.GET.get("cliente", "")
        context["selected_situation"] = self.request.GET.get("situacao", "")
        return context


class DatabaseCreateView(LoginRequiredMixin, CreateView):
    model = DatabaseInstance
    form_class = DatabaseInstanceForm
    template_name = "backups/database_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Banco cadastrado.")
        return super().form_valid(form)


class DatabaseUpdateView(LoginRequiredMixin, UpdateView):
    model = DatabaseInstance
    form_class = DatabaseInstanceForm
    template_name = "backups/database_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Banco atualizado.")
        return super().form_valid(form)


class DatabaseDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Excluir banco é só para administradores (decisão do clarify)."""

    model = DatabaseInstance
    template_name = "backups/database_confirm_delete.html"
    success_url = reverse_lazy("backups:dashboard")

    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def form_valid(self, form):
        messages.success(self.request, "Banco excluído.")
        return super().form_valid(form)


class DatabaseDetailView(LoginRequiredMixin, DetailView):
    model = DatabaseInstance
    template_name = "backups/database_detail.html"
    context_object_name = "database"

    def get_queryset(self):
        return DatabaseInstance.objects.prefetch_related(
            Prefetch("runs", queryset=BackupRun.objects.select_related("registered_by"))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Token recém-gerado: lido da sessão uma única vez e descartado.
        context["new_api_token"] = self.request.session.pop(
            f"new_api_token_{self.object.pk}", None
        )
        return context


class BackupRunCreateView(LoginRequiredMixin, CreateView):
    model = BackupRun
    form_class = BackupRunForm
    template_name = "backups/run_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.database = get_object_or_404(DatabaseInstance, pk=kwargs["database_pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["database"] = self.database
        return context

    def form_valid(self, form):
        form.instance.database = self.database
        form.instance.registered_by = self.request.user
        messages.success(self.request, "Execução de backup registrada.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("backups:database_detail", kwargs={"pk": self.database.pk})


class BackupRunUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Corrigir execução: autor do registro ou administrador."""

    model = BackupRun
    form_class = BackupRunForm
    template_name = "backups/run_form.html"

    def test_func(self):
        return self.get_object().can_be_edited_by(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["database"] = self.object.database
        return context

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        messages.success(self.request, "Execução atualizada.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "backups:database_detail", kwargs={"pk": self.object.database_id}
        )


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser


class ApiTokenGenerateView(StaffRequiredMixin, View):
    """Gera (ou rotaciona) o token da API. Só admin, só via POST."""

    def post(self, request, pk):
        database = get_object_or_404(DatabaseInstance, pk=pk)
        token = database.generate_api_token()
        # Padrão post/redirect/get: o token viaja na sessão e é exibido
        # uma única vez na tela seguinte. Nunca fica salvo no banco.
        request.session[f"new_api_token_{database.pk}"] = token
        messages.success(
            request,
            "Token gerado. Copie agora: ele não será exibido de novo.",
        )
        return redirect(database.get_absolute_url())


class ApiTokenRevokeView(StaffRequiredMixin, View):
    """Revoga o token: o script daquele banco para de conseguir registrar."""

    def post(self, request, pk):
        database = get_object_or_404(DatabaseInstance, pk=pk)
        database.revoke_api_token()
        messages.success(request, "Token revogado.")
        return redirect(database.get_absolute_url())


def home_redirect(request):
    return redirect("backups:dashboard")
