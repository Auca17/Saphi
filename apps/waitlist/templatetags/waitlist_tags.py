"""Waitlist template helpers."""

import phonenumbers
from django import template
from django.utils.safestring import mark_safe

from apps.waitlist.landing_art import band_plants, underground_panels
from saphi_art.icon import plant_icon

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


# --- landing art -----------------------------------------------------
# The SVGs below are generated from internal descriptors only (saphi_art and
# apps.waitlist.landing_art) — no user input reaches the markup — so they are
# safe to inline.


@register.simple_tag
def landing_under():
    """The four underground panels: key, caption, tone and the SVG."""
    return [{**p, "svg": mark_safe(p["svg"])} for p in underground_panels()]  # noqa: S308


@register.simple_tag
def plan_icon(species_key: str, x: float, y: float, d: float, produce: bool = True):
    """The icon a plant has on the plan, as a nested <svg> centred on (x, y),
    `d` wide, inside a parent viewBox (the landing's sandbox mockup).
    `produce=False` keeps the tree: here it is its shadow that matters."""
    view, inner = plant_icon(species_key, produce=produce)
    return mark_safe(  # noqa: S308
        f'<svg x="{x - d / 2:g}" y="{y - d / 2:g}" width="{d:g}" height="{d:g}" '
        f'viewBox="{view}" overflow="visible">{inner}</svg>'
    )


@register.simple_tag
def landing_band():
    """The "Más plantas" band: real catalog species (see band_plants)."""
    return band_plants()
