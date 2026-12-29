# auth_app/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    DG = "DG", "Directeur Général"
    COMPTABLE = "COMPTABLE", "Comptable"
    SECRETAIRE = "SECRETAIRE", "Secrétaire / Caissière"
    MAGASINIER = "MAGASINIER", "Responsable Stock / Magasinier"
    COMMERCIAL = "COMMERCIAL", "Commercial / Chiffrage"
    CHEF_CHANTIER = "CHEF_CHANTIER", "Chef de chantier"
    EMPLOYE = "EMPLOYE", "Employé / Poseur terrain"
    CLIENT = "CLIENT", "Client (Portail)"


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYE,
    )
    telephone = models.CharField(max_length=30, blank=True, null=True)
    photo_profil = models.ImageField(
        upload_to="avatars/",
        blank=True,
        null=True,
    )
    must_change_credentials = models.BooleanField(
        default=False,
        help_text="Force le changement d'identifiant/mot de passe à la 1re connexion.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_interne(self) -> bool:
        return self.role != Role.CLIENT

    @property
    def is_dg(self) -> bool:
        return self.is_superuser or self.role == Role.DG

    def __str__(self):
        nom = self.get_full_name() or self.username
        return f"{nom} ({self.get_role_display()})"