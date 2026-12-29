# auth_app/forms.py
import secrets
from django import forms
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