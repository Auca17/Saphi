"""Phone number normalization for the waitlist.

The signup asks for a WhatsApp number in any country, picked through a
country selector that defaults to Argentina. Numbers are validated for the
selected region with ``phonenumbers`` and stored as E.164.

Argentine numbers keep the canonical ``+549XXXXXXXXXXX`` form (the "9" marks
a mobile when dialing internationally — WhatsApp needs it, and one canonical
form makes the unique constraint dedupe the two ways of writing the same
line). phonenumbers cannot reliably tell AR mobiles from landlines (they
share area-code patterns), so any valid AR number is accepted.
"""

from functools import cache

import phonenumbers
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from phonenumbers import geocoder

DEFAULT_REGION = "AR"

AR_INVALID_MESSAGE = _(
    "Revisá el número: tiene que ser un celular de Argentina, por ejemplo 261 555 1234."
)
GENERIC_INVALID_MESSAGE = _("Revisá el número: no parece válido para ese país.")

# Argentina goes first in the country selector, then the countries a Mendoza
# user is most likely to have a number from; the rest follow alphabetically.
COMMON_REGIONS = ("CL", "UY", "PY", "BO", "BR", "PE", "ES", "MX", "US")


def _flag(region: str) -> str:
    """Regional-indicator emoji for an ISO 3166-1 alpha-2 code (e.g. AR → 🇦🇷)."""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in region)


def _region_name(region: str) -> str:
    """Spanish country name for a region, from phonenumbers' geocoder data."""
    example = phonenumbers.example_number(region)
    if example is None:
        return region
    return geocoder.country_name_for_number(example, "es") or region


@cache
def region_choices() -> tuple[tuple[str, str], ...]:
    """``(region, label)`` pairs for the country ``<select>``.

    Labels are "flag +dial Name" (e.g. "🇦🇷 +54 Argentina") so the collapsed
    select still shows flag and dial code when the name is truncated.
    """
    first = (DEFAULT_REGION, *COMMON_REGIONS)
    rest = sorted(
        (r for r in phonenumbers.SUPPORTED_REGIONS if r not in first),
        key=lambda r: _region_name(r).casefold(),
    )
    return tuple(
        (r, f"{_flag(r)} +{phonenumbers.country_code_for_region(r)} {_region_name(r)}")
        for r in (*first, *rest)
    )


def normalize_phone(raw: str, region: str = DEFAULT_REGION) -> str:
    """Return the E.164 form of a number valid for ``region``.

    Argentine numbers get the canonical ``+549…`` form. A number typed in
    international format keeps its own country code regardless of ``region``.

    Raises ValidationError (with the Rioplatense UI message for the region)
    when the input is not a valid number.
    """
    region = (region or DEFAULT_REGION).upper()
    try:
        parsed = phonenumbers.parse((raw or "").strip(), region)
    except phonenumbers.NumberParseException:
        raise ValidationError(_invalid_message(region)) from None

    if not phonenumbers.is_valid_number(parsed):
        raise ValidationError(_invalid_message(region, parsed))

    e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    if parsed.country_code == 54 and not e164.startswith("+549"):
        return "+549" + e164[3:]
    return e164


def _invalid_message(region: str, parsed=None):
    is_ar = parsed.country_code == 54 if parsed else region == "AR"
    return AR_INVALID_MESSAGE if is_ar else GENERIC_INVALID_MESSAGE
