"""Waitlist signup form: WhatsApp-or-email contact and Rioplatense messages."""

from django import forms
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Signup, Zone
from .phone import DEFAULT_REGION, normalize_phone, region_choices

NO_CONTACT_MESSAGE = _("Dejanos tu WhatsApp o tu email para avisarte.")
DUPLICATE_WHATSAPP_MESSAGE = _("Ya estás anotado con ese número.")
DUPLICATE_EMAIL_MESSAGE = _("Ya estás anotado con ese email.")
CONSENT_MESSAGE = _("Necesitamos tu permiso para escribirte.")

_REQUIRED = {"required": _("Completá este dato.")}
_INVALID_CHOICE = {"invalid_choice": _("Elegí una opción de la lista.")}


class SignupForm(forms.Form):
    name = forms.CharField(
        max_length=120,
        error_messages=_REQUIRED | {"required": _("Decinos tu nombre.")},
    )
    country = forms.ChoiceField(
        choices=region_choices(),
        required=False,
        error_messages=_INVALID_CHOICE,
    )
    whatsapp = forms.CharField(max_length=40, required=False)
    email = forms.EmailField(
        required=False,
        error_messages={"invalid": _("Revisá el email.")},
    )
    zone = forms.ChoiceField(
        choices=Zone.choices,
        error_messages=_REQUIRED | _INVALID_CHOICE | {"required": _("Elegí tu zona.")},
    )
    space_type = forms.ChoiceField(
        choices=Signup.SpaceType.choices,
        error_messages=_REQUIRED | _INVALID_CHOICE | {"required": _("Contanos qué espacio tenés.")},
    )
    irrigation = forms.ChoiceField(
        choices=Signup.Irrigation.choices,
        required=False,
        error_messages=_INVALID_CHOICE,
    )
    interests = forms.MultipleChoiceField(
        choices=list(Signup.INTEREST_CHOICES.items()),
        required=False,
        error_messages=_INVALID_CHOICE,
    )
    consent = forms.BooleanField(error_messages={"required": CONSENT_MESSAGE})

    def clean_whatsapp(self):
        raw = self.cleaned_data["whatsapp"]
        if not raw:
            return None
        return normalize_phone(raw, self.cleaned_data.get("country"))

    def clean_email(self):
        email = self.cleaned_data.get("email")
        return email.lower() if email else None

    def clean(self):
        cleaned = super().clean()
        whatsapp = cleaned.get("whatsapp")
        email = cleaned.get("email")

        if (
            not whatsapp
            and not email
            and "whatsapp" not in self.errors
            and "email" not in self.errors
        ):
            self.add_error("whatsapp", ValidationError(NO_CONTACT_MESSAGE))

        if whatsapp and Signup.objects.filter(whatsapp=whatsapp).exists():
            self.add_error("whatsapp", ValidationError(DUPLICATE_WHATSAPP_MESSAGE))
        if email and Signup.objects.filter(email=email).exists():
            self.add_error("email", ValidationError(DUPLICATE_EMAIL_MESSAGE))
        return cleaned

    def save(self, *, nursery, source):
        """Create the Signup. Returns None when a contact raced us to it."""
        data = self.cleaned_data
        signup = Signup(
            name=data["name"],
            whatsapp=data["whatsapp"],
            country=data.get("country") or DEFAULT_REGION,
            email=data["email"],
            zone=data["zone"],
            space_type=data["space_type"],
            irrigation=data.get("irrigation", ""),
            interests=data.get("interests", []),
            nursery=nursery,
            source=source,
            consent_at=timezone.now(),
        )
        try:
            signup.save()
        except IntegrityError:
            if signup.whatsapp and Signup.objects.filter(whatsapp=signup.whatsapp).exists():
                self.add_error("whatsapp", ValidationError(DUPLICATE_WHATSAPP_MESSAGE))
            else:
                self.add_error("email", ValidationError(DUPLICATE_EMAIL_MESSAGE))
            return None
        return signup
