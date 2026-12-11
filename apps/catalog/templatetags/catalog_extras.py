"""Template helpers for catalog and glossary pages."""

from django import template
from django.utils.translation import gettext_lazy as _

from ..glosslink import GlossLinker

register = template.Library()


@register.simple_tag(takes_context=True)
def gloss(context, text):
    """Link glossary terms in `text` (first occurrence per page only)."""
    if "gloss_linker" not in context:
        context["gloss_linker"] = GlossLinker()
    return context["gloss_linker"].link(text)


@register.filter
def rng(minimum, maximum):
    """Render a min/max cm range: "60" when equal, "30–60" otherwise."""
    if minimum == maximum:
        return str(minimum)
    return f"{minimum}–{maximum}"


def _metres(cm):
    """cm -> metres with a comma decimal and no trailing zeros (120 -> '1,2')."""
    return str(round(cm / 100, 2)).rstrip("0").rstrip(".").replace(".", ",")


@register.filter
def msize(minimum, maximum):
    """A beginner-readable size range: metres once it reaches 1 m
    ("8 m", "1–1,5 m"), centimetres below ("60 cm", "30–80 cm")."""
    if maximum >= 100:
        unit, fmt = " m", _metres
    else:
        unit, fmt = " cm", str
    if minimum == maximum:
        return f"{fmt(minimum)}{unit}"
    return f"{fmt(minimum)}–{fmt(maximum)}{unit}"


@register.simple_tag
def riego(water):
    """Beginner word for the 1–10 water score. Thresholds: 7+ 'seguido'
    (water often), 4–6 'medio', 1–3 'poco' (it mostly looks after itself)."""
    if water >= 7:
        return _("seguido")
    if water >= 4:
        return _("medio")
    return _("poco")


@register.filter
def current(value, expected):
    """ARIA-friendly "true"/"false" for aria-current on filter links."""
    return "true" if str(value) == expected else "false"


@register.filter
def comma(value):
    """Decimal with a comma, as in Spanish (6,5)."""
    return str(value).replace(".", ",")
