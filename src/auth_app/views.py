# auth_app/views.py
import json
import logging
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import User, Role
from .forms import PersonnelCreateForm, ChangeCredentialsForm
from .tasks import send_credentials_email_task

logger = logging.getLogger(__name__)


def is_dg(user):
    return user.is_authenticated and user.is_dg


def _post_login_redirect(user):
    if user.is_interne and user.must_change_credentials:
        return redirect("auth_app:change_credentials")
    if user.is_dg:
        return redirect("directeur_app:dg_dashboard")
    return redirect("auth_app:change_credentials")


def get_personnel_context(extra=None):
    personnel = User.objects.exclude(role=Role.CLIENT).order_by("-created_at")
    ctx = {
        "personnel": personnel,
        "roles_internes": [(k, v) for k, v in Role.choices if k != Role.CLIENT],
        "total_employes": personnel.count(),
        "total_actifs": personnel.filter(is_active=True).count(),
        "total_inactifs": personnel.filter(is_active=False).count(),
        "total_pending_creds": personnel.filter(must_change_credentials=True).count(),
    }
    if extra:
        ctx.update(extra)
    return ctx


_personnel_context = get_personnel_context


def login_erp_view(request):
    if request.user.is_authenticated and request.user.is_interne:
        return _post_login_redirect(request.user)

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_interne:
            login(request, user)
            return _post_login_redirect(user)
        messages.error(request, "Identifiants invalides ou accès non autorisé.")

    return render(request, "auth_templates/login.html")


@login_required
def logout_view(request):
    logout(request)
    return redirect("auth_app:login")


@login_required
def change_credentials_view(request):
    if not request.user.is_interne:
        messages.error(request, "Accès réservé au personnel interne.")
        return redirect("auth_app:login")

    forced = request.user.must_change_credentials
    if request.method == "POST":
        form = ChangeCredentialsForm(request.user, request.POST)
        if form.is_valid():
            user, changes = form.save()
            if changes["password_changed"]:
                update_session_auth_hash(request, user)

            if changes["username_changed"] and changes["password_changed"]:
                msg = f"Identifiant (@{user.username}) et mot de passe mis à jour avec succès."
            elif changes["username_changed"]:
                msg = f"Votre identifiant a été mis à jour : @{user.username}."
            else:
                msg = "Votre mot de passe a été mis à jour avec succès."

            messages.success(request, msg)
            if changes["was_forced"] and user.is_dg:
                return redirect("directeur_app:dg_dashboard")
            return redirect("auth_app:change_credentials")
    else:
        form = ChangeCredentialsForm(request.user)

    return render(
        request,
        "auth_templates/change_credentials.html",
        {
            "form": form,
            "forced": forced,
        },
    )


@user_passes_test(is_dg)
@require_POST
def personnel_create_htmx(request):
    form = PersonnelCreateForm(request.POST)
    if form.is_valid():
        user, raw_password = form.save()
        display_name = user.get_full_name() or user.username
        if user.email:
            login_url = request.build_absolute_uri(reverse("auth_app:login"))
            try:
                send_credentials_email_task.delay(user.pk, raw_password, login_url=login_url)
                toast_msg = f"Compte créé pour {display_name} — identifiants envoyés par e-mail."
                toast_type = "success"
            except Exception as exc:
                logger.warning(
                    "Impossible de planifier l'envoi d'e-mail pour %s : %s",
                    user.username,
                    exc,
                )
                toast_msg = (
                    f"Compte créé pour {display_name} "
                    "(envoi e-mail asynchrone indisponible, transmettez les identifiants affichés)."
                )
                toast_type = "warning"
        else:
            toast_msg = f"Compte créé pour {display_name} (aucun e-mail renseigné)."
            toast_type = "success"

        response = render(
            request,
            "partials/auth/personnel_table.html",
            _personnel_context({
                "oob_update": True,
                "created_user": user,
                "raw_password": raw_password,
            }),
        )
        response["HX-Trigger"] = json.dumps({
            "closeModal": True,
            "showToast": {
                "type": toast_type,
                "message": toast_msg,
            },
        })
        return response
    return render(
        request,
        "partials/auth/personnel_form.html",
        {"form": form},
        status=422,
    )


@user_passes_test(is_dg)
def personnel_edit_htmx(request, pk):
    membre = get_object_or_404(User.objects.exclude(role=Role.CLIENT), pk=pk)
    if request.method == "POST":
        form = PersonnelCreateForm(request.POST, instance=membre)
        if form.is_valid():
            updated_user, _ = form.save()
            response = render(
                request,
                "partials/auth/personnel_table.html",
                _personnel_context({"oob_update": True}),
            )
            response["HX-Trigger"] = json.dumps({
                "closeModal": True,
                "showToast": {
                    "type": "success",
                    "message": f"Profil mis à jour : {updated_user.get_full_name() or updated_user.username}.",
                },
            })
            return response
        return render(
            request,
            "partials/auth/personnel_form.html",
            {"form": form, "membre": membre},
            status=422,
        )
    form = PersonnelCreateForm(instance=membre)
    return render(
        request,
        "partials/auth/personnel_form.html",
        {"form": form, "membre": membre},
    )


@user_passes_test(is_dg)
@require_POST
def personnel_toggle_active_htmx(request, pk):
    membre = get_object_or_404(User.objects.exclude(role=Role.CLIENT), pk=pk)
    if membre != request.user:
        membre.is_active = not membre.is_active
        membre.save(update_fields=["is_active"])
        statut = "activé" if membre.is_active else "désactivé"
        toast = {
            "type": "success",
            "message": f"Compte {statut} : {membre.get_full_name() or membre.username}.",
        }
    else:
        toast = {
            "type": "warning",
            "message": "Impossible de désactiver votre propre compte.",
        }
    response = render(
        request,
        "partials/auth/personnel_table.html",
        _personnel_context({"oob_update": True}),
    )
    response["HX-Trigger"] = json.dumps({"showToast": toast})
    return response
