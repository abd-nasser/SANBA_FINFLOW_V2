# auth_app/tasks.py
import logging
from smtplib import SMTPException

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives, send_mail
from django.template.loader import render_to_string
from django.urls import reverse

from .models import Role, User

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_credentials_email_task(self, user_id, raw_password, login_url=None):
    """
    Envoie par e-mail (texte + HTML) les identifiants temporaires d'un compte nouvellement créé.
    Réutilisable pour le personnel interne et pour les clients avec portail activé.
    """
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        logger.warning("send_credentials_email_task: utilisateur introuvable (id=%s)", user_id)
        return False

    if not user.email:
        logger.info("send_credentials_email_task: aucun e-mail renseigné pour %s", user.username)
        return False

    if not login_url:
        base_url = settings.SITE_BASE_URL.rstrip("/")
        login_url = f"{base_url}{reverse('auth_app:login')}"

    recipient_name = user.get_full_name() or user.username
    account_label = (
        "Portail Client"
        if user.role == Role.CLIENT
        else f"ERP ({user.get_role_display()})"
    )

    context = {
        "recipient_name": recipient_name,
        "account_label": account_label,
        "username": user.username,
        "raw_password": raw_password,
        "login_url": login_url,
    }

    subject = (
        "Bienvenue sur le Portail Client — SANBA FinFlow v2"
        if user.role == Role.CLIENT
        else "Vos identifiants d'accès ERP — SANBA FinFlow v2"
    )
    text_body = render_to_string("emails/credentials_welcome.txt", context)
    html_body = render_to_string("emails/credentials_welcome.html", context)

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")

    try:
        message.send(fail_silently=False)
    except (SMTPException, OSError) as exc:
        logger.warning(
            "Échec d'envoi de l'e-mail d'identifiants à %s (tentative %s/%s): %s",
            user.email,
            self.request.retries + 1,
            self.max_retries,
            exc,
        )
        raise self.retry(exc=exc)

    logger.info("E-mail d'identifiants envoyé à %s (%s)", user.email, user.username)
    return True
