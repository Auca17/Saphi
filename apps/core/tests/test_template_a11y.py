"""Fast template a11y checks — no browser required.

These are the cheap guarantees the browser QA script (scripts/measure_viewport.py)
verifies visually: every icon-only button/link has an accessible name, and every
<input> has a label. Catching them here keeps the browser run short.
"""

import re
from pathlib import Path

import pytest

TEMPLATES_DIR = Path(__file__).resolve().parents[3] / "templates"

# templates/profile/ is owned by a parallel change and excluded here on purpose.
SKIP_DIRS = {"profile"}

TAG_RE = re.compile(r"<(button|a)\b([^>]*)>(.*?)</\1>", re.DOTALL | re.IGNORECASE)
INPUT_RE = re.compile(r"<input\b([^>]*)>", re.IGNORECASE)
LABEL_RE = re.compile(r"<label\b([^>]*)>", re.IGNORECASE)
TEMPLATE_SYNTAX_RE = re.compile(r"{%.*?%}|{#.*?#}", re.DOTALL)
SVG_RE = re.compile(r"<svg\b.*?</svg>|<use\b[^>]*/?>", re.DOTALL | re.IGNORECASE)
NAME_ATTR_RE = re.compile(r"aria-label(?:ledby)?\s*=")
VISUALLY_HIDDEN_RE = re.compile(r'class="[^"]*(?:visually-hidden|sr-only)')


def _template_files():
    files = sorted(TEMPLATES_DIR.rglob("*.html"))
    return [f for f in files if not (set(f.relative_to(TEMPLATES_DIR).parts) & SKIP_DIRS)]


def _visible_text(inner: str) -> str:
    """Text a screen reader would announce: drop svgs, tags and {% include %}s.

    {% translate %}/{% blocktranslate %} and {{ var }} produce text, so they
    count as a name; other {% tags %} (include/if/for) do not.
    """
    inner = SVG_RE.sub("", inner)
    non_text_tags = (
        "include|if|elif|else|endif|for|endfor|with|endwith|url|load|comment|endcomment"
        "|csrf_token|spaceless|endspaceless|firstof|cycle|empty|as"
    )
    inner = re.sub(r"{%\s*(?:" + non_text_tags + r")\b[^%]*%}", "", inner)
    inner = re.sub(r"{#.*?#}", "", inner)
    inner = re.sub(r"<[^>]+>", "", inner)
    return inner.strip()


@pytest.mark.parametrize("path", _template_files(), ids=lambda p: p.name)
def test_icon_only_controls_have_names(path):
    html = path.read_text(encoding="utf-8")
    problems = []
    for tag, attrs, inner in TAG_RE.findall(html):
        name_attr = "aria-label" if NAME_ATTR_RE.search(attrs) else ""
        if _visible_text(inner) or name_attr or VISUALLY_HIDDEN_RE.search(inner):
            continue
        # Icon-only control with no accessible name.
        problems.append(f"<{tag}{attrs.strip()[:60]}…> in {path.name}")
    assert not problems, f"icon-only {path.name}: {problems}"


@pytest.mark.parametrize("path", _template_files(), ids=lambda p: p.name)
def test_inputs_have_labels(path):
    html = path.read_text(encoding="utf-8")
    labels_for = set(re.findall(r'for="([^"]+)"', html))
    open_labels = [m.start() for m in re.finditer(r"<label\b[^>]*>", html)]
    close_labels = [m.start() for m in re.finditer(r"</label>", html)]

    def wrapped_in_label(pos):
        return any(
            o < pos and (not close_labels or pos < min(c for c in close_labels if c > o))
            for o in open_labels
            if o < pos
        )

    problems = []
    for m in INPUT_RE.finditer(html):
        attrs = m.group(1)
        if re.search(r'type="hidden"', attrs):
            continue
        if NAME_ATTR_RE.search(attrs):
            continue
        id_m = re.search(r'id="([^"]+)"', attrs)
        if id_m and id_m.group(1) in labels_for:
            continue
        if wrapped_in_label(m.start()):
            continue
        problems.append(f"<input{attrs.strip()[:60]}…> in {path.name}")
    assert not problems, f"unlabeled inputs in {path.name}: {problems}"
