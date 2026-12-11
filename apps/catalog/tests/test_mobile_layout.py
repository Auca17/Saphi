"""Mobile-layout regression guards for the public pages (R1 and R2).

R1: nothing may overflow horizontally down to 320 px. Layout measurements
live in ``scripts/measure_viewport.py`` (headless Chrome, real viewport);
here we assert the static invariants that keep the templates/CSS from
reintroducing fixed widths or unbreakable value cells.

R2: public pages never leak internal provenance — repo paths like
``prototype/saphi-prototype.html`` stay in the admin only.
"""

import re
from pathlib import Path

import pytest

from apps.catalog.models import GlossaryTerm, Plant

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
OWNED_CSS = list((ROOT / "static" / "css").glob("*.css"))
OWNED_TEMPLATES = list((ROOT / "templates").rglob("*.html"))

# Everything a visitor can open without logging in.
INDEX_PAGES = ["/", "/privacidad/", "/catalogo/", "/glosario/"]


def public_pages():
    pages = list(INDEX_PAGES)
    pages += [f"/catalogo/{p.slug}/" for p in Plant.objects.all()]
    pages += [f"/glosario/{t.slug}/" for t in GlossaryTerm.objects.all()]
    return pages


# width/min-width pin an element to a size; max-width is a cap and is allowed.
FIXED_WIDTH = re.compile(r"\b(?:(min|max)-)?width\s*:\s*(\d+(?:\.\d+)?)\s*px")


def fixed_widths_over_320(text):
    return [
        m.group(0)
        for m in FIXED_WIDTH.finditer(text)
        if m.group(1) != "max" and float(m.group(2)) > 320
    ]


CSS_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
NOWRAP = re.compile(r"white-space\s*:\s*nowrap")


class TestNoHorizontalOverflowSources:
    """Static guards: no wide fixed widths, no nowrap on value cells."""

    def test_no_fixed_widths_over_320px_in_owned_css(self):
        assert OWNED_CSS, "expected at least one owned stylesheet"
        for css in OWNED_CSS:
            wide = fixed_widths_over_320(css.read_text(encoding="utf-8"))
            assert not wide, f"{css.name}: fixed widths over 320px: {wide}"

    def test_no_fixed_widths_over_320px_in_templates(self):
        assert OWNED_TEMPLATES, "expected at least one owned template"
        for tpl in OWNED_TEMPLATES:
            wide = fixed_widths_over_320(tpl.read_text(encoding="utf-8"))
            assert not wide, f"{tpl.name}: fixed widths over 320px: {wide}"

    def test_nowrap_only_allowed_on_pills(self):
        # Value cells (.kv), mono measurements and row text must wrap; only
        # tiny status pills may stay on one line. .sow chips are also exempt:
        # they live inside an overflow-x:auto strip, so nowrap cannot push the
        # page wider — it only makes the strip scroll.
        allowed = (".pill", ".sow a")
        for css in OWNED_CSS:
            for selector, body in CSS_RULE.findall(css.read_text(encoding="utf-8")):
                if NOWRAP.search(body):
                    assert any(a in selector for a in allowed), (
                        f"{css.name}: white-space:nowrap not allowed on {selector.strip()}"
                    )

    def test_rendered_pages_have_no_nowrap_or_wide_inline_styles(self, client):
        for url in public_pages():
            html = client.get(url).content.decode()
            assert "nowrap" not in html, f"{url} renders a nowrap style"
            wide = fixed_widths_over_320(html)
            assert not wide, f"{url}: inline fixed widths: {wide}"


class TestNoInternalProvenance:
    """R2: repo paths and internal source labels never reach the UI."""

    def test_public_pages_do_not_leak_repo_paths(self, client):
        for url in public_pages():
            html = client.get(url).content.decode()
            assert "prototype/" not in html, f"{url} leaks a repo path"
            assert ".html" not in html, f"{url} leaks a file name"

    def test_plant_sheet_keeps_sources_off_the_page(self, client):
        """Evidence is a glossary tap behind the confidence pill now —
        no footnote paragraphs, no provenance labels."""
        html = client.get("/catalogo/tomate/").content.decode()
        assert "Fuentes:" not in html
        assert "prototype" not in html
        assert "/glosario/relacion-entre-plantas/" in html
