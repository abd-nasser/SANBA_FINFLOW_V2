# client_app/tests.py
import json
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from auth_app.models import Role, User
from .models import Client, TypeClient


class ClientAppTests(TestCase):
    def setUp(self):
        self.password = "SanbaPass!2026"
        self.dg = User.objects.create_user(
            username="dg.clients",
            password=self.password,
            first_name="Directeur",
            last_name="General",
            role=Role.DG,
            must_change_credentials=False,
        )
        self.secretaire = User.objects.create_user(
            username="secr.clients",
            password=self.password,
            first_name="Awa",
            last_name="Diallo",
            role=Role.SECRETAIRE,
            must_change_credentials=False,
        )
        self.employe = User.objects.create_user(
            username="emp.terrain",
            password=self.password,
            first_name="Paul",
            last_name="Zongo",
            role=Role.EMPLOYE,
            must_change_credentials=False,
        )
        self.list_url = reverse("client_app:client_list")
        self.create_url = reverse("client_app:client_create")
        self.portal_url = reverse("client_app:client_dashboard")
        self.login_url = reverse("auth_app:login")
        self.dg_url = reverse("directeur_app:dg_dashboard")
        self.credentials_url = reverse("auth_app:change_credentials")

    def test_access_control_client_management(self):
        # Anonyme -> login
        res = self.client.get(self.list_url)
        self.assertRedirects(res, f"{self.login_url}?next={self.list_url}")

        # Employé -> 403
        self.client.force_login(self.employe)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)

        # DG et Secrétaire -> 200
        self.client.force_login(self.dg)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)
        self.client.force_login(self.secretaire)
        self.assertEqual(self.client.get(self.list_url).status_code, 200)

    def test_create_name_only_client_without_portal(self):
        self.client.force_login(self.secretaire)
        with patch("client_app.services.send_credentials_email_task.delay") as mock_delay:
            res = self.client.post(
                self.create_url,
                {
                    "nom": "Monsieur Kaboré",
                    "type_client": TypeClient.PARTICULIER,
                    "telephone": "",
                    "email": "",
                    "adresse": "",
                },
            )
        self.assertEqual(res.status_code, 200)
        mock_delay.assert_not_called()
        client = Client.objects.get(nom="Monsieur Kaboré")
        self.assertFalse(client.has_portal)
        self.assertIsNone(client.user)
        self.assertEqual(client.created_by, self.secretaire)

    def test_create_client_with_portal_by_dg_and_email_task(self):
        self.client.force_login(self.dg)
        with patch("client_app.services.send_credentials_email_task.delay") as mock_delay:
            res = self.client.post(
                self.create_url,
                {
                    "nom": "Faso BTP SARL",
                    "type_client": TypeClient.PROFESSIONNEL,
                    "telephone": "+226 70 11 22 33",
                    "email": "direction@fasobtp.bf",
                    "adresse": "Ouaga 2000",
                    "activer_portail": "on",
                },
            )
        self.assertEqual(res.status_code, 200)
        client = Client.objects.get(nom="Faso BTP SARL")
        self.assertTrue(client.has_portal)
        self.assertEqual(client.user.role, Role.CLIENT)
        self.assertTrue(client.user.must_change_credentials)
        self.assertContains(res, client.user.username)
        mock_delay.assert_called_once()
        args, kwargs = mock_delay.call_args
        self.assertEqual(args[0], client.user.pk)
        self.assertTrue(args[1])
        self.assertTrue(kwargs["login_url"].endswith(self.login_url))

    def test_create_client_with_portal_survives_broker_failure(self):
        self.client.force_login(self.secretaire)
        with patch(
            "client_app.services.send_credentials_email_task.delay",
            side_effect=ConnectionError("Redis down"),
        ):
            res = self.client.post(
                self.create_url,
                {
                    "nom": "Atelier Horizon",
                    "type_client": TypeClient.PROFESSIONNEL,
                    "email": "contact@horizon.bf",
                    "activer_portail": "on",
                },
            )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Client.objects.get(nom="Atelier Horizon").has_portal)
        trigger = json.loads(res["HX-Trigger"])
        self.assertEqual(trigger["showToast"]["type"], "warning")

    def test_activate_portal_later_on_existing_client(self):
        client = Client.objects.create(
            nom="Mme Sawadogo",
            type_client=TypeClient.PARTICULIER,
            email="sawadogo@client.bf",
            created_by=self.dg,
        )
        self.client.force_login(self.secretaire)
        activate_url = reverse("client_app:client_activate_portal", args=[client.pk])

        with patch("client_app.services.send_credentials_email_task.delay") as mock_delay:
            res = self.client.post(activate_url)
        self.assertEqual(res.status_code, 200)
        client.refresh_from_db()
        self.assertTrue(client.has_portal)
        self.assertEqual(client.user.role, Role.CLIENT)
        self.assertTrue(client.user.must_change_credentials)
        mock_delay.assert_called_once()

        # Double activation refusée proprement (warning toast, pas de doublon User)
        user_pk = client.user.pk
        res_dup = self.client.post(activate_url)
        self.assertEqual(res_dup.status_code, 200)
        client.refresh_from_db()
        self.assertEqual(client.user.pk, user_pk)
        trigger = json.loads(res_dup["HX-Trigger"])
        self.assertEqual(trigger["showToast"]["type"], "warning")

    def test_edit_client_updates_fields(self):
        client = Client.objects.create(
            nom="Ancien Nom",
            type_client=TypeClient.PARTICULIER,
            created_by=self.dg,
        )
        self.client.force_login(self.dg)
        edit_url = reverse("client_app:client_edit", args=[client.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 200)
        res = self.client.post(
            edit_url,
            {
                "nom": "Nouveau Nom SA",
                "type_client": TypeClient.PROFESSIONNEL,
                "telephone": "+226 75 00 00 00",
                "email": "info@nouveau.bf",
                "adresse": "Karpala",
            },
        )
        self.assertEqual(res.status_code, 200)
        client.refresh_from_db()
        self.assertEqual(client.nom, "Nouveau Nom SA")
        self.assertEqual(client.type_client, TypeClient.PROFESSIONNEL)
        self.assertFalse(client.has_portal)

    def test_client_login_forced_credential_change_and_portal_isolation(self):
        portal_user = User.objects.create_user(
            username="cli.test.1234",
            password=self.password,
            first_name="Client Test",
            role=Role.CLIENT,
            must_change_credentials=True,
        )
        Client.objects.create(
            nom="Client Test",
            type_client=TypeClient.PARTICULIER,
            user=portal_user,
            created_by=self.dg,
        )

        # Login client -> forcé vers change_credentials
        res = self.client.post(
            self.login_url,
            {"username": portal_user.username, "password": self.password},
        )
        self.assertRedirects(res, self.credentials_url)

        # Middleware bloque le portail tant que non changé
        self.assertRedirects(self.client.get(self.portal_url), self.credentials_url)

        # Changement d'identifiant + mot de passe -> redirigé vers ClientDashboardView
        new_pw = "ClientStrong!2026"
        res_change = self.client.post(
            self.credentials_url,
            {
                "username": "client.test.perso",
                "current_password": self.password,
                "new_password1": new_pw,
                "new_password2": new_pw,
            },
        )
        self.assertRedirects(res_change, self.portal_url)
        portal_user.refresh_from_db()
        self.assertEqual(portal_user.username, "client.test.perso")
        self.assertFalse(portal_user.must_change_credentials)

        # Portail accessible en lecture seule avec lien Mes identifiants
        res_portal = self.client.get(self.portal_url)
        self.assertEqual(res_portal.status_code, 200)
        self.assertTemplateUsed(res_portal, "client_templates/client_dashboard.html")
        self.assertContains(res_portal, "Client Test")
        self.assertContains(res_portal, self.credentials_url)

        # Isolation stricte : 403 sur /dg/ et /clients/
        self.assertEqual(self.client.get(self.dg_url).status_code, 403)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)

    def test_internal_users_forbidden_on_client_portal(self):
        self.client.force_login(self.dg)
        self.assertEqual(self.client.get(self.portal_url).status_code, 403)
        self.client.force_login(self.secretaire)
        self.assertEqual(self.client.get(self.portal_url).status_code, 403)

    def test_dg_dashboard_links_to_client_list(self):
        self.client.force_login(self.dg)
        res = self.client.get(self.dg_url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, self.list_url)
