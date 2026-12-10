"""Template helpers for catalog and glossary pages."""

from django import template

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


@register.filter
def current(value, expected):
    """ARIA-friendly "true"/"false" for aria-current on filter links."""
    return "true" if str(value) == expected else "false"


@register.filter
def comma(value):
    """Decimal with a comma, as in Spanish (6,5)."""
    return str(value).replace(".", ",")
