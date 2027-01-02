# client_app/forms.py
from django import forms
from .models import Client


class ClientForm(forms.ModelForm):
    activer_portail = forms.BooleanField(
        required=False,
        label="Créer avec un compte portail client",
        help_text="Génère automatiquement un identifiant et un mot de passe temporaire (envoyés par e-mail si renseigné).",
    )

    class Meta:
        model = Client
        fields = ["nom", "type_client", "telephone", "email", "adresse"]
        error_messages = {
            "nom": {
                "required": "Veuillez saisir le nom ou la raison sociale du client.",
            },
            "email": {
                "invalid": "Veuillez saisir une adresse e-mail valide.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # L'option d'activation à la création est masquée en édition (bouton dédié dans le tableau)
        if self.instance and self.instance.pk:
            self.fields.pop("activer_portail", None)

        input_cls = (
            "sanba-input w-full h-11 rounded-xl border border-neutral-300 bg-white "
            "px-3.5 text-sm font-medium text-neutral-900 placeholder:text-neutral-400 "
            "placeholder:font-normal transition-all focus:outline-none"
        )
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({
                    "class": "h-4 w-4 rounded border-neutral-300 text-[#a80f01] focus:ring-[#a80f01]/30 cursor-pointer accent-[#a80f01]"
                })
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs.update({
                    "class": (
                        "sanba-input w-full rounded-xl border border-neutral-300 bg-white "
                        "px-3.5 py-2.5 text-sm font-medium text-neutral-900 placeholder:text-neutral-400 "
                        "placeholder:font-normal transition-all focus:outline-none resize-none"
                    ),
                    "rows": 2,
                })
            else:
                field.widget.attrs.update({"class": input_cls})

        self.fields["nom"].widget.attrs["placeholder"] = "ex. Société Faso BTP ou Moussa Ouédraogo"
        self.fields["telephone"].widget.attrs["placeholder"] = "ex. +226 70 00 00 00"
        self.fields["email"].widget.attrs["placeholder"] = "ex. contact@client.bf (optionnel)"
        self.fields["adresse"].widget.attrs["placeholder"] = "Quartier, ville, repère (optionnel)"
