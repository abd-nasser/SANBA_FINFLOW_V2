# client_app/views.py
import json
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, render
from django.views import View
from django.views.generic import TemplateView

from auth_app.models import Role
from .forms import ClientForm
from .models import Client, TypeClient
from .services import enqueue_client_credentials_email, provision_client_portal_account


class ClientManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Autorise uniquement le DG (ou superuser) et la Secrétaire."""

    def test_func(self):
        user = self.request.user
        return user.is_dg or user.role == Role.SECRETAIRE


class ClientRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restreint l'accès au Portail Client aux comptes de rôle CLIENT uniquement."""

    def test_func(self):
        return self.request.user.role == Role.CLIENT


def get_client_context(extra=None):
    clients = Client.objects.select_related("user", "created_by").order_by("-created_at")
    ctx = {
        "clients": clients,
        "types_client": TypeClient.choices,
        "total_clients": clients.count(),
        "total_avec_portail": clients.filter(user__isnull=False).count(),
        "total_sans_compte": clients.filter(user__isnull=True).count(),
        "total_pro": clients.filter(type_client=TypeClient.PROFESSIONNEL).count(),
    }
    if extra:
        ctx.update(extra)
    return ctx


def _email_toast_suffix(email_status):
    if email_status == "sent":
        return " — identifiants envoyés par e-mail.", "success"
    if email_status == "broker_error":
        return " (envoi e-mail indisponible, transmettez les identifiants affichés).", "warning"
    return " (aucun e-mail renseigné, transmettez les identifiants affichés).", "success"


class ClientListView(ClientManagerRequiredMixin, TemplateView):
    template_name = "client_templates/client_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_client_context({"form": ClientForm()}))
        return context


class ClientCreateHTMXView(ClientManagerRequiredMixin, View):
    def post(self, request):
        form = ClientForm(request.POST)
        if not form.is_valid():
            return render(
                request,
                "partials/client/client_form.html",
                {"form": form},
                status=422,
            )

        client = form.save(commit=False)
        client.created_by = request.user
        client.save()

        extra_ctx = {"oob_update": True}
        toast_type = "success"
        toast_msg = f"Client « {client.nom} » créé (sans compte portail)."

        if form.cleaned_data.get("activer_portail"):
            portal_user, raw_password = provision_client_portal_account(client)
            email_status = enqueue_client_credentials_email(portal_user, raw_password, request)
            suffix, toast_type = _email_toast_suffix(email_status)
            toast_msg = f"Client « {client.nom} » créé avec portail{suffix}"
            extra_ctx.update({
                "created_client": client,
                "created_user": portal_user,
                "raw_password": raw_password,
            })

        response = render(
            request,
            "partials/client/client_table.html",
            get_client_context(extra_ctx),
        )
        response["HX-Trigger"] = json.dumps({
            "closeModal": True,
            "showToast": {"type": toast_type, "message": toast_msg},
        })
        return response


class ClientEditHTMXView(ClientManagerRequiredMixin, View):
    def get(self, request, pk):
        client = get_object_or_404(Client.objects.select_related("user"), pk=pk)
        form = ClientForm(instance=client)
        return render(
            request,
            "partials/client/client_form.html",
            {"form": form, "client": client},
        )

    def post(self, request, pk):
        client = get_object_or_404(Client.objects.select_related("user"), pk=pk)
        form = ClientForm(request.POST, instance=client)
        if not form.is_valid():
            return render(
                request,
                "partials/client/client_form.html",
                {"form": form, "client": client},
                status=422,
            )

        updated = form.save()
        response = render(
            request,
            "partials/client/client_table.html",
            get_client_context({"oob_update": True}),
        )
        response["HX-Trigger"] = json.dumps({
            "closeModal": True,
            "showToast": {
                "type": "success",
                "message": f"Fiche client mise à jour : {updated.nom}.",
            },
        })
        return response


class ClientActivatePortalHTMXView(ClientManagerRequiredMixin, View):
    def post(self, request, pk):
        client = get_object_or_404(Client.objects.select_related("user"), pk=pk)
        if client.has_portal:
            response = render(
                request,
                "partials/client/client_table.html",
                get_client_context({"oob_update": True}),
            )
            response["HX-Trigger"] = json.dumps({
                "showToast": {
                    "type": "warning",
                    "message": f"Le portail de « {client.nom} » est déjà activé.",
                }
            })
            return response

        portal_user, raw_password = provision_client_portal_account(client)
        email_status = enqueue_client_credentials_email(portal_user, raw_password, request)
        suffix, toast_type = _email_toast_suffix(email_status)

        response = render(
            request,
            "partials/client/client_table.html",
            get_client_context({
                "oob_update": True,
                "created_client": client,
                "created_user": portal_user,
                "raw_password": raw_password,
            }),
        )
        response["HX-Trigger"] = json.dumps({
            "showToast": {
                "type": toast_type,
                "message": f"Portail activé pour « {client.nom} »{suffix}",
            }
        })
        return response


class ClientDashboardView(ClientRequiredMixin, TemplateView):
    template_name = "client_templates/client_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        client_profile = Client.objects.filter(user=self.request.user).first()
        context["client_profile"] = client_profile
        return context
