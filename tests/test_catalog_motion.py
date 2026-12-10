"""Catalog card sway gating: art thumbs animate only while the row is
hovered/focused or scrolled into view (IntersectionObserver -> .live),
so a long list doesn't burn battery offscreen on a mid-range phone."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = (ROOT / "templates/catalog/_plant_list.html").read_text(encoding="utf-8")
INDEX = (ROOT / "templates/catalog/index.html").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")
JS_PATH = ROOT / "static/js/catalog.js"


def test_rows_show_species_art():
    assert "{% plant_art" in LIST
    assert "cat-art" in LIST


def test_sway_paused_by_default():
    assert re.search(r"\.cat-art[^{]*\{[^}]*animation-play-state:\s*paused", CSS)


def test_sway_runs_on_hover_focus_and_in_view():
    assert re.search(
        r"\.cat-row[^}]*(:hover|:focus-within)[^}]*animation-play-state:\s*running",
        CSS,
    )
    assert ".live" in CSS


def test_observer_toggles_live_class():
    js = JS_PATH.read_text(encoding="utf-8")
    assert "IntersectionObserver" in js
    assert re.search(r'classList\.toggle\("live"', js)


def test_observer_survives_htmx_swaps():
    """Search re-renders #catalogo-lista; new rows must be re-observed."""
    js = JS_PATH.read_text(encoding="utf-8")
    assert "htmx:afterSwap" in js


def test_script_loaded_on_catalog_page():
    assert "js/catalog.js" in INDEX
