"""json_script that carries the page CSP nonce.

Django's built-in filter emits a <script type="application/json"> with no
nonce, which script-src would block.
"""

import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.html import _json_script_escapes, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def json_script_nonce(context, value, element_id):
    nonce = context.get("csp_nonce", "")
    # Same escape as Django's json_script: < > & become unicode escapes, then the
    # JSON is marked safe so format_html does not turn quotes into &quot;.
    json_str = json.dumps(value, cls=DjangoJSONEncoder).translate(_json_script_escapes)
    return format_html(
        '<script id="{}" type="application/json" nonce="{}">{}</script>',
        element_id,
        nonce,
        mark_safe(json_str),  # noqa: S308
    )
