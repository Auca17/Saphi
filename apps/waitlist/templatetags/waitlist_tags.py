"""Waitlist template helpers."""

import phonenumbers
from django import template
from django.utils.safestring import mark_safe

from apps.waitlist.landing_art import band_plants, beat_styles, roots_svg
from saphi_art import TOP_D, top_marker_inner_svg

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


# --- landing v2 art -----------------------------------------------------
# The SVGs below are generated from internal descriptors only (saphi_art and
# apps.waitlist.landing_art) — no user input reaches the markup — so they are
# safe to inline.


@register.simple_tag
def landing_roots():
    """The scroll-drawn ground + roots: a narrow (phone) and a wide
    (desktop) layout; CSS shows the one that fits."""
    return mark_safe(roots_svg("narrow") + roots_svg("wide"))  # noqa: S308


@register.simple_tag
def landing_beats():
    """Inline placement (both layouts) of each caption at its root tip."""
    return beat_styles()


@register.simple_tag
def top_marker(species_key: str, x: float, y: float, d: float, cls: str = ""):
    """A sandbox top-down marker, as a nested <svg> placed at (x, y) with
    diameter `d` inside a parent viewBox (the landing's sandbox mockup)."""
    inner = top_marker_inner_svg(species_key)
    return mark_safe(  # noqa: S308
        f'<svg class="{cls}" x="{x - d / 2:g}" y="{y - d / 2:g}" width="{d:g}" height="{d:g}" '
        f'viewBox="0 0 {TOP_D} {TOP_D}" overflow="visible">{inner}</svg>'
    )


@register.simple_tag
def landing_band():
    """The "Más plantas" band: real catalog species (see band_plants)."""
    return band_plants()
