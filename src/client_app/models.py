# client_app/models.py
from django.conf import settings
from django.db import models


class TypeClient(models.TextChoices):
    PARTICULIER = "PARTICULIER", "Particulier"
    PROFESSIONNEL = "PROFESSIONNEL", "Professionnel / BTP / Architecte"


class Client(models.Model):
    nom = models.CharField(
        max_length=200,
        verbose_name="Nom / Raison sociale",
    )
    type_client = models.CharField(
        max_length=20,
        choices=TypeClient.choices,
        default=TypeClient.PARTICULIER,
        verbose_name="Type de client",
    )
    telephone = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        verbose_name="Téléphone / WhatsApp",
    )
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name="E-mail",
    )
    adresse = models.TextField(
        blank=True,
        default="",
        verbose_name="Adresse / Localisation",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_profile",
        verbose_name="Compte portail client",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clients_crees",
        verbose_name="Créé par",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Client"
        verbose_name_plural = "Clients"

    @property
    def has_portal(self) -> bool:
        return self.user_id is not None

    def __str__(self):
        return f"{self.nom} ({self.get_type_client_display()})"
