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


def test_names_are_attached_to_each_plant():
    body = roots_fn()
    assert "labelZone" not in body, "the detached label band above the chart is back"
    assert 'class="rt-name"' in body
    assert "stackLabels(" in body, "plant names must stack per plant, not in a global row"


def test_ground_line_and_sky():
    body = roots_fn()
    assert 'class="ground"' in body
    assert 'class="sky"' in body


def test_roots_end_at_a_labelled_depth():
    body = roots_fn()
    assert 'class="rt-tip"' in body
    assert re.search(r"\$\{it\.root_depth_cm\} cm", body), "the tip must say its depth in cm"


def test_depth_scale_on_the_side():
    body = roots_fn()
    assert "depthStep(" in body
    assert 'class="depth-unit"' in body


def test_overlapping_root_zones_are_tinted():
    assert re.search(r"\.overlap\s*\{[^}]*fill:", CSS)
    assert 'class="overlap"' in roots_fn()
