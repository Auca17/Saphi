"""Waitlist template helpers."""

import phonenumbers
from django import template

register = template.Library()


@register.filter
def dial_code(region: str) -> str:
    """ "+54" for a region code — the compact label of the country selector."""
    code = phonenumbers.country_code_for_region((region or "").upper())
    return f"+{code}" if code else ""


@register.simple_tag(takes_context=True)
def email_contact_active(context) -> bool:
    """True when the signup form should open on the email contact pane:
    a posted `contact=email` marker, a filled email or an email error."""
    request = context.get("request")
    if request is not None and request.POST.get("contact") == "email":
        return True
    form = context.get("form")
    if form is None:
        return False
    email = form["email"]
    return bool(email.value() or email.errors)
