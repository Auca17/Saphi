"""S4: the "Ver raíces" cross-section reads without explanation.

Grep pins on static/js/sandbox.js (the chart is client-rendered): each
plant stands on a ground line at its x with its name attached to it (no
detached row of names with leader lines above the chart), its roots end
at a labelled real depth, a cm scale runs down the side, and touching
root zones are tinted.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")


def roots_fn() -> str:
    m = re.search(r"async function drawRoots\(\) \{([\s\S]*?)\n\}\n", JS)
    assert m, "drawRoots not found"
    return m.group(1)


def test_names_sit_in_place_at_the_root_tip():
    """Founder: no names stacked above the chart. Each plant's name and
    depth sit on its root tip ("Hortensia · 60 cm"), moved by a
    collision search with a leader line when the tip is crowded."""
    body = roots_fn()
    assert "labelZone" not in body and 'class="rt-name"' not in body
    assert "stackLabels(" not in body
    assert 'class="rt-tag' in body
    assert "placeTag(" in body
    assert re.search(r"· \$\{[^}]*root_depth_cm\} cm", body)


def test_roots_are_drawn_per_root_type_not_as_art_blobs():
    body = roots_fn()
    assert "rootStrokes(" in body
    assert "f.svg" not in body


def test_list_groups_species_and_moves_to_the_panel_on_desktop():
    assert "groupRoots(" in JS
    info = re.search(r"function drawInfo\(\) \{([\s\S]*?)\n\}\n", JS).group(1)
    assert "rootsListHTML(" in info


def test_ground_line_and_sky():
    body = roots_fn()
    assert 'class="ground"' in body
    assert 'class="sky"' in body


def test_roots_end_at_a_labelled_depth():
    body = roots_fn()
    assert 'class="rt-tipdot"' in body


def test_depth_scale_on_the_side():
    body = roots_fn()
    assert "depthStep(" in body
    assert 'class="depth-unit"' in body


def test_overlapping_root_zones_are_tinted():
    assert re.search(r"\.overlap\s*\{[^}]*fill:", CSS)
    assert 'class="overlap"' in roots_fn()
