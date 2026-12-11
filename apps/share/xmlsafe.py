"""Escape user-controlled strings for SVG/XML.

xml.sax.saxutils.escape does not escape quotes, so it is unsafe inside
attribute values (a space named `x" onload="..."` injected a handler). XML
1.0 also forbids most control characters; a name containing one made the
postal SVG unparseable. Use `text()` for element content and `attr()` for
anything inside an attribute value.
"""

import re
from xml.sax.saxutils import escape

_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")
_ATTR = {'"': "&quot;", "'": "&#x27;"}


def text(value) -> str:
    return escape(_ILLEGAL.sub("", str(value)))


def attr(value) -> str:
    return escape(_ILLEGAL.sub("", str(value)), _ATTR)
