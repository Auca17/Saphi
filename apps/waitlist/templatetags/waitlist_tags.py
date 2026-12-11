"""Waitlist template helpers."""

import phonenumbers
from django import template

register = template.Library()


@register.filter
def dial_code(region: str) -> str:
    """ "+54" for a region code — the compact label of the country selector."""
    code = phonenumbers.country_code_for_region((region or "").upper())
    return f"+{code}" if code else ""
