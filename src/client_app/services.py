# client_app/services.py
import logging
import secrets
from django.db import transaction
from django.urls import reverse
from django.utils.text import slugify

from auth_app.models import Role, User
from auth_app.tasks import send_credentials_email_task

logger = logging.getLogger(__name__)


def _generate_unique_client_username(nom: str) -> str:
    slug = slugify(nom or "client").replace("-", ".")
    base = slug[:16].strip(".") or "client"
    for _ in range(20):
        candidate = f"cli.{base}.{secrets.token_hex(2)}"
        if not User.objects.filter(username__iexact=candidate).exists():
            return candidate
    return f"cli.{secrets.token_hex(6)}"


def provision_client_portal_account(client):
    """
    Crée et associe un compte User (role=CLIENT, must_change_credentials=True)
    à une fiche Client existante sans compte.
    """
    if client.user_id is not None:
        raise ValueError("Ce client dispose déjà d'un compte portail.")

    with transaction.atomic():
        username = _generate_unique_client_username(client.nom)
        raw_password = secrets.token_urlsafe(8)
        user = User(
            username=username,
            first_name=(client.nom or "")[:150],
            email=(client.email or "").strip(),
            telephone=client.telephone or None,
            role=Role.CLIENT,
            must_change_credentials=True,
            is_active=True,
        )
        user.set_password(raw_password)
        user.save()

        client.user = user
        client.save(update_fields=["user", "updated_at"])

    return user, raw_password


def enqueue_client_credentials_email(user, raw_password, request):
    """
    Planifie l'envoi asynchrone des identifiants portail via Celery.
    Retourne 'sent', 'no_email' ou 'broker_error'.
    """
    if not user.email:
        return "no_email"

    login_url = request.build_absolute_uri(reverse("auth_app:login"))
    try:
        send_credentials_email_task.delay(user.pk, raw_password, login_url=login_url)
        return "sent"
    except Exception as exc:
        logger.warning(
            "Impossible de planifier l'envoi d'e-mail portail client pour %s : %s",
            user.username,
            exc,
        )
        return "broker_error"
