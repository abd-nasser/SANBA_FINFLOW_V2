# auth_app/forms.py
import secrets
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator, ASCIIUsernameValidator
from django.core.exceptions import ValidationError
from .models import User, Role


class PersonnelCreateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "telephone", "role", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Empêche de créer un client depuis le CRUD personnel interne
        self.fields["role"].choices = [
            (k, v) for k, v in Role.choices if k != Role.CLIENT
        ]
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({
                    "class": "h-4 w-4 rounded border-neutral-300 text-[#a80f01] focus:ring-[#a80f01]/30 cursor-pointer accent-[#a80f01]"
                })
            else:
                field.widget.attrs.update({
                    "class": "sanba-input w-full h-11 rounded-xl border border-neutral-300 bg-white px-3.5 text-sm font-medium text-neutral-900 placeholder:text-neutral-400 placeholder:font-normal transition-all focus:outline-none"
                })
        self.fields["first_name"].widget.attrs["placeholder"] = "ex. Jean"
        self.fields["last_name"].widget.attrs["placeholder"] = "ex. Kouassi"
        self.fields["email"].widget.attrs["placeholder"] = "ex. j.kouassi@sanba.ci"
        self.fields["telephone"].widget.attrs["placeholder"] = "ex. +225 07 00 00 00 00"

    def save(self, commit=True):
        user = super().save(commit=False)
        raw_password = None
        if not user.pk:
            base = (user.first_name or "emp").lower().replace(" ", "")
            user.username = f"{base}.{secrets.token_hex(2)}"
            raw_password = secrets.token_urlsafe(8)
            user.set_password(raw_password)
            user.must_change_credentials = True
        if commit:
            user.save()
            if raw_password:
                print(f"Utilisateur créé : {user.username} avec mot de passe temporaire : {raw_password}")
        return user, raw_password


class ChangeCredentialsForm(forms.Form):
    username = forms.CharField(
        label="Nouvel identifiant",
        max_length=150,
        min_length=3,
        validators=[UnicodeUsernameValidator()],
        error_messages={
            "required": "Veuillez saisir un identifiant.",
            "min_length": "L’identifiant doit contenir au moins 3 caractères.",
            "max_length": "L’identifiant ne peut pas dépasser 150 caractères.",
            "invalid": "Saisissez un identifiant valide (lettres, chiffres et caractères @/./+/-/_ uniquement).",
        },
    )
    current_password = forms.CharField(
        label="Mot de passe actuel",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        error_messages={
            "required": "Veuillez confirmer votre mot de passe actuel.",
        },
    )
    new_password1 = forms.CharField(
        label="Nouveau mot de passe",
        strip=False,
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        error_messages={
            "required": "Veuillez choisir un nouveau mot de passe.",
        },
    )
    new_password2 = forms.CharField(
        label="Confirmer le nouveau mot de passe",
        strip=False,
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        error_messages={
            "required": "Veuillez confirmer votre nouveau mot de passe.",
        },
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        kwargs.setdefault("initial", {"username": user.username})
        super().__init__(*args, **kwargs)

        if self.user.must_change_credentials:
            self.fields["new_password1"].required = True
            self.fields["new_password2"].required = True

        input_cls = (
            "sanba-input w-full h-12 rounded-xl border border-neutral-300 bg-white "
            "pl-11 pr-12 text-sm font-medium text-neutral-900 placeholder:text-neutral-400 "
            "placeholder:font-normal shadow-xs transition-all focus:outline-none"
        )
        self.fields["username"].widget.attrs.update({
            "class": input_cls.replace("pr-12", "pr-4"),
            "placeholder": "ex. jean.kouassi",
            "autocomplete": "username",
            "spellcheck": "false",
            "autocapitalize": "none",
        })
        for field_name in ("current_password", "new_password1", "new_password2"):
            self.fields[field_name].widget.attrs.update({
                "class": input_cls + " placeholder:tracking-widest",
                "placeholder": "••••••••••••",
            })

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exclude(pk=self.user.pk).exists():
            raise ValidationError("Cet identifiant est déjà utilisé par un autre compte.")
        return username

    def clean_current_password(self):
        current_password = self.cleaned_data["current_password"]
        if not self.user.check_password(current_password):
            raise ValidationError("Le mot de passe actuel est incorrect.")
        return current_password

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get("username")
        new_password1 = cleaned_data.get("new_password1")
        new_password2 = cleaned_data.get("new_password2")

        # Si l'un des deux champs mot de passe est renseigné, les deux sont requis
        if (new_password1 or new_password2) and not (new_password1 and new_password2):
            if not new_password1:
                self.add_error("new_password1", "Veuillez saisir le nouveau mot de passe.")
            if not new_password2:
                self.add_error("new_password2", "Veuillez confirmer le nouveau mot de passe.")
        elif new_password1 and new_password2:
            if new_password1 != new_password2:
                self.add_error("new_password2", "Les deux nouveaux mots de passe ne correspondent pas.")
            elif self.user.must_change_credentials and self.user.check_password(new_password1):
                self.add_error(
                    "new_password1",
                    "Veuillez choisir un mot de passe différent du mot de passe temporaire.",
                )
            else:
                # Valide le mot de passe en tenant compte du futur identifiant
                old_username = self.user.username
                if username:
                    self.user.username = username
                try:
                    validate_password(new_password1, user=self.user)
                except ValidationError as exc:
                    self.add_error("new_password1", exc)
                finally:
                    self.user.username = old_username

        username_changed = bool(username and username != self.user.username)
        password_changed = bool(new_password1)
        if not self.user.must_change_credentials and not self.errors:
            if not username_changed and not password_changed:
                raise ValidationError(
                    "Aucune modification détectée. Changez votre identifiant ou saisissez un nouveau mot de passe."
                )

        return cleaned_data

    def save(self, commit=True):
        username = self.cleaned_data["username"]
        new_password = self.cleaned_data.get("new_password1")

        username_changed = username != self.user.username
        password_changed = bool(new_password)
        was_forced = self.user.must_change_credentials

        update_fields = ["updated_at"]
        if username_changed:
            self.user.username = username
            update_fields.append("username")
        if password_changed:
            self.user.set_password(new_password)
            update_fields.append("password")
        if was_forced:
            self.user.must_change_credentials = False
            update_fields.append("must_change_credentials")

        if commit:
            self.user.save(update_fields=update_fields)

        return self.user, {
            "username_changed": username_changed,
            "password_changed": password_changed,
            "was_forced": was_forced,
        }