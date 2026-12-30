# directeur_app/views.py
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import TemplateView

from auth_app.forms import PersonnelCreateForm
from auth_app.views import get_personnel_context


class DGRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restreint l'accès aux utilisateurs authentifiés ayant le rôle DG (ou superuser)."""

    def test_func(self):
        return self.request.user.is_dg


class DGDashboardView(DGRequiredMixin, TemplateView):
    template_name = "directeur_templates/dg_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_personnel_context({"form": PersonnelCreateForm()}))
        return context
