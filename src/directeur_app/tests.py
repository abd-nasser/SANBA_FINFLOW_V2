# directeur_app/tests.py
from django.test import TestCase
from django.urls import reverse

from auth_app.models import Role, User


class DGDashboardViewTests(TestCase):
    def setUp(self):
        self.password = "SanbaPass!2026"
        self.dg = User.objects.create_user(
            username="dg.boss",
            password=self.password,
            first_name="Directeur",
            last_name="General",
            role=Role.DG,
            must_change_credentials=False,
        )
        self.secretaire = User.objects.create_user(
            username="secr.user",
            password=self.password,
            first_name="Awa",
            last_name="Diallo",
            role=Role.SECRETAIRE,
            must_change_credentials=False,
        )
        self.client_user = User.objects.create_user(
            username="client.ext",
            password=self.password,
            role=Role.CLIENT,
            must_change_credentials=False,
        )
        self.url = reverse("directeur_app:dg_dashboard")
        self.login_url = reverse("auth_app:login")

    def test_url_resolves_to_dg_path(self):
        self.assertEqual(self.url, "/dg/")

    def test_anonymous_redirected_to_login(self):
        res = self.client.get(self.url)
        self.assertRedirects(res, f"{self.login_url}?next={self.url}")

    def test_non_dg_authenticated_gets_403(self):
        self.client.force_login(self.secretaire)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, 403)

    def test_dg_gets_dashboard_with_context(self):
        self.client.force_login(self.dg)
        res = self.client.get(self.url)
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, "directeur_templates/dg_dashboard.html")
        for key in (
            "form",
            "personnel",
            "roles_internes",
            "total_employes",
            "total_actifs",
            "total_inactifs",
            "total_pending_creds",
        ):
            self.assertIn(key, res.context)
        # Clients excluded from personnel KPI
        self.assertEqual(res.context["total_employes"], 2)
