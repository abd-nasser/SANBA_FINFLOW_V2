# auth_app/tests.py
import json
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User, Role
from .tasks import send_credentials_email_task


class ChangeCredentialsTests(TestCase):
    def setUp(self):
        self.temp_password = "TempPassword!99"
        self.new_password = "SanbaStrong!2026"
        self.dg = User.objects.create_user(
            username="dg.admin",
            password=self.temp_password,
            first_name="Directeur",
            last_name="General",
            role=Role.DG,
            must_change_credentials=False,
        )
        self.secretaire = User.objects.create_user(
            username="secr.a1b2",
            password=self.temp_password,
            first_name="Awa",
            last_name="Diallo",
            role=Role.SECRETAIRE,
            must_change_credentials=True,
        )
        self.client_user = User.objects.create_user(
            username="client.ext",
            password=self.temp_password,
            role=Role.CLIENT,
            must_change_credentials=False,
        )
        self.credentials_url = reverse("auth_app:change_credentials")
        self.login_url = reverse("auth_app:login")
        self.dg_url = reverse("directeur_app:dg_dashboard")
        self.logout_url = reverse("auth_app:logout")

    def test_anonymous_redirected_to_login(self):
        res = self.client.get(self.credentials_url)
        self.assertRedirects(res, f"{self.login_url}?next={self.credentials_url}")

    def test_login_redirects_forced_user_to_change_credentials(self):
        res = self.client.post(
            self.login_url,
            {"username": self.secretaire.username, "password": self.temp_password},
        )
        self.assertRedirects(res, self.credentials_url)

    def test_middleware_blocks_other_pages_when_forced(self):
        self.client.force_login(self.secretaire)
        res = self.client.get(self.dg_url)
        self.assertRedirects(res, self.credentials_url)

        # HTMX request receives HX-Redirect
        res_htmx = self.client.get(self.dg_url, HTTP_HX_REQUEST="true")
        self.assertEqual(res_htmx.status_code, 204)
        self.assertEqual(res_htmx["HX-Redirect"], self.credentials_url)

        # Logout remains accessible
        res_logout = self.client.get(self.logout_url)
        self.assertRedirects(res_logout, self.login_url)

    def test_forced_first_login_requires_new_different_password(self):
        self.client.force_login(self.secretaire)

        # Missing new password
        res = self.client.post(
            self.credentials_url,
            {"username": "awa.diallo", "current_password": self.temp_password},
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context["form"].errors.get("new_password1"))

        # Reusing temporary password
        res = self.client.post(
            self.credentials_url,
            {
                "username": "awa.diallo",
                "current_password": self.temp_password,
                "new_password1": self.temp_password,
                "new_password2": self.temp_password,
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("temporaire", res.context["form"].errors["new_password1"][0])

        # Valid change clears flag and keeps session active
        res = self.client.post(
            self.credentials_url,
            {
                "username": "awa.diallo",
                "current_password": self.temp_password,
                "new_password1": self.new_password,
                "new_password2": self.new_password,
            },
            follow=True,
        )
        self.assertRedirects(res, reverse("client_app:client_list"))
        self.secretaire.refresh_from_db()
        self.assertEqual(self.secretaire.username, "awa.diallo")
        self.assertFalse(self.secretaire.must_change_credentials)
        self.assertTrue(self.secretaire.check_password(self.new_password))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.secretaire.pk)

    def test_forced_dg_redirected_to_dashboard_after_update(self):
        self.dg.must_change_credentials = True
        self.dg.save(update_fields=["must_change_credentials"])
        self.client.force_login(self.dg)

        res = self.client.post(
            self.credentials_url,
            {
                "username": self.dg.username,
                "current_password": self.temp_password,
                "new_password1": self.new_password,
                "new_password2": self.new_password,
            },
        )
        self.assertRedirects(res, self.dg_url)
        self.dg.refresh_from_db()
        self.assertFalse(self.dg.must_change_credentials)

    def test_non_dg_user_login_avoids_redirect_loop(self):
        self.secretaire.must_change_credentials = False
        self.secretaire.save(update_fields=["must_change_credentials"])
        res = self.client.post(
            self.login_url,
            {"username": self.secretaire.username, "password": self.temp_password},
        )
        self.assertRedirects(res, reverse("client_app:client_list"))

    def test_voluntary_username_only_change(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": "dg.sanba",
                "current_password": self.temp_password,
                "new_password1": "",
                "new_password2": "",
            },
        )
        self.assertRedirects(res, self.credentials_url)
        self.dg.refresh_from_db()
        self.assertEqual(self.dg.username, "dg.sanba")
        self.assertTrue(self.dg.check_password(self.temp_password))

    def test_voluntary_password_only_change_keeps_session(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": self.dg.username,
                "current_password": self.temp_password,
                "new_password1": self.new_password,
                "new_password2": self.new_password,
            },
        )
        self.assertRedirects(res, self.credentials_url)
        self.dg.refresh_from_db()
        self.assertTrue(self.dg.check_password(self.new_password))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.dg.pk)

    def test_rejects_duplicate_username_case_insensitive(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": "SECR.A1B2",
                "current_password": self.temp_password,
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("déjà utilisé", res.context["form"].errors["username"][0])

    def test_rejects_wrong_current_password(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": "dg.new",
                "current_password": "WrongPassword!",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("incorrect", res.context["form"].errors["current_password"][0])

    def test_rejects_noop_voluntary_submission(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": self.dg.username,
                "current_password": self.temp_password,
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context["form"].non_field_errors())

    def test_rejects_mismatched_new_passwords(self):
        self.client.force_login(self.dg)
        res = self.client.post(
            self.credentials_url,
            {
                "username": self.dg.username,
                "current_password": self.temp_password,
                "new_password1": self.new_password,
                "new_password2": "DifferentPass!99",
            },
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("correspondent", res.context["form"].errors["new_password2"][0])

    def test_client_user_can_access_change_credentials(self):
        self.client.force_login(self.client_user)
        res = self.client.get(self.credentials_url)
        self.assertEqual(res.status_code, 200)
        self.assertTemplateUsed(res, "auth_templates/change_credentials.html")

    def test_dg_dashboard_contains_credentials_link(self):
        self.client.force_login(self.dg)
        res = self.client.get(self.dg_url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, self.credentials_url)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="SANBA FinFlow <no-reply@sanba.local>",
    SITE_BASE_URL="http://127.0.0.1:8000",
)
class CredentialsEmailTaskTests(TestCase):
    def setUp(self):
        self.dg = User.objects.create_user(
            username="dg.mailer",
            password="StrongPassword!2026",
            first_name="Directeur",
            last_name="General",
            role=Role.DG,
            must_change_credentials=False,
        )
        self.employe = User.objects.create_user(
            username="jean.a1b2",
            password="TempPassword!2026",
            first_name="Jean",
            last_name="Kouassi",
            email="jean.kouassi@sanba.test",
            role=Role.CHEF_CHANTIER,
            must_change_credentials=True,
        )
        self.client_user = User.objects.create_user(
            username="cli.c3d4",
            password="TempClient!2026",
            first_name="Moussa",
            last_name="Ouedraogo",
            email="moussa@client.test",
            role=Role.CLIENT,
            must_change_credentials=True,
        )

    def test_task_sends_html_and_text_email_for_internal_user(self):
        result = send_credentials_email_task.run(
            self.employe.pk,
            "TempPass99",
            login_url="http://127.0.0.1:8000/",
        )
        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        msg = mail.outbox[0]
        self.assertEqual(msg.to, ["jean.kouassi@sanba.test"])
        self.assertIn("ERP", msg.subject)
        self.assertIn("Jean Kouassi", msg.body)
        self.assertIn("jean.a1b2", msg.body)
        self.assertIn("TempPass99", msg.body)
        self.assertIn("http://127.0.0.1:8000/", msg.body)
        self.assertEqual(len(msg.alternatives), 1)
        html, mime = msg.alternatives[0]
        self.assertEqual(mime, "text/html")
        self.assertIn("#a80f01", html)
        self.assertIn("jean.a1b2", html)
        self.assertIn("TempPass99", html)

    def test_task_works_for_client_portal_user(self):
        result = send_credentials_email_task.run(self.client_user.pk, "ClientTemp88")
        self.assertTrue(result)
        self.assertEqual(len(mail.outbox), 1)
        msg = mail.outbox[0]
        self.assertIn("Portail Client", msg.subject)
        self.assertIn("Moussa Ouedraogo", msg.body)
        self.assertIn("cli.c3d4", msg.body)
        self.assertIn("ClientTemp88", msg.body)
        self.assertIn("http://127.0.0.1:8000/", msg.body)

    def test_task_skips_missing_email_and_missing_user(self):
        self.employe.email = ""
        self.employe.save(update_fields=["email"])
        self.assertFalse(send_credentials_email_task.run(self.employe.pk, "TempPass99"))
        self.assertFalse(send_credentials_email_task.run(999999, "TempPass99"))
        self.assertEqual(len(mail.outbox), 0)

    def test_personnel_create_enqueues_celery_task_when_email_provided(self):
        self.client.force_login(self.dg)
        with patch("auth_app.views.send_credentials_email_task.delay") as mock_delay:
            res = self.client.post(
                reverse("auth_app:personnel_create"),
                {
                    "first_name": "Awa",
                    "last_name": "Traore",
                    "email": "awa.traore@sanba.test",
                    "telephone": "+226 70 00 00 00",
                    "role": Role.SECRETAIRE,
                    "is_active": "on",
                },
            )
        self.assertEqual(res.status_code, 200)
        created = User.objects.get(email="awa.traore@sanba.test")
        mock_delay.assert_called_once()
        args, kwargs = mock_delay.call_args
        self.assertEqual(args[0], created.pk)
        self.assertTrue(args[1])
        self.assertTrue(kwargs["login_url"].endswith(reverse("auth_app:login")))
        trigger = json.loads(res["HX-Trigger"])
        self.assertEqual(trigger["showToast"]["type"], "success")
        self.assertIn("e-mail", trigger["showToast"]["message"])

    def test_personnel_create_skips_task_without_email(self):
        self.client.force_login(self.dg)
        with patch("auth_app.views.send_credentials_email_task.delay") as mock_delay:
            res = self.client.post(
                reverse("auth_app:personnel_create"),
                {
                    "first_name": "Paul",
                    "last_name": "Zongo",
                    "email": "",
                    "telephone": "+226 70 00 00 01",
                    "role": Role.EMPLOYE,
                    "is_active": "on",
                },
            )
        self.assertEqual(res.status_code, 200)
        mock_delay.assert_not_called()

    def test_personnel_create_survives_broker_failure(self):
        self.client.force_login(self.dg)
        with patch(
            "auth_app.views.send_credentials_email_task.delay",
            side_effect=ConnectionError("Redis down"),
        ):
            res = self.client.post(
                reverse("auth_app:personnel_create"),
                {
                    "first_name": "Issa",
                    "last_name": "Sawadogo",
                    "email": "issa@sanba.test",
                    "telephone": "+226 70 00 00 02",
                    "role": Role.MAGASINIER,
                    "is_active": "on",
                },
            )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(User.objects.filter(email="issa@sanba.test").exists())
        trigger = json.loads(res["HX-Trigger"])
        self.assertEqual(trigger["showToast"]["type"], "warning")
