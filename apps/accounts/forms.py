"""Login forms: email to request a code, 6-digit code to verify."""

from django import forms
from django.utils.translation import gettext_lazy as _


class EmailForm(forms.Form):
    email = forms.EmailField(
        error_messages={
            "required": _("Decinos tu email."),
            "invalid": _("Revisá el email."),
        }
    )

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class CodeForm(forms.Form):
    code = forms.RegexField(
        regex=r"^\d{6}$",
        error_messages={
            "required": _("Escribí el código de 6 dígitos."),
            "invalid": _("El código tiene 6 números."),
        },
    )
