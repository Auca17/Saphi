"""Plants on the plan (demo-v4 S5): source pins on static/js/sandbox.js
and static/css/app.css, same convention as tests/test_sandbox_motion.py.
The label math runs for real in apps/spaces/tests/test_plan_math.py."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
APP_CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")


def _svg_fn():
    return re.search(r"function sandboxSVG\(scale\) \{([\s\S]*?)\n\}", JS).group(1)


def test_footprint_is_soil_edged_in_the_plant_color_not_a_colored_disc():
    body = re.search(r'<ellipse class="body"[^`]*`', _svg_fn()).group(0)
    assert 'stroke="${c.color}"' in body
    assert 'fill="${c.color}"' not in body
    assert re.search(r"\.sbx \.pl ellipse\.body \{[^}]*fill: var\(--fp-soil\)", APP_CSS)


def test_each_drawing_sits_on_a_contact_shadow():
    svg = _svg_fn()
    assert 'id="pl-cast"' in svg and 'class="pl-cast"' in svg
    assert svg.index('class="pl-cast"') < svg.index('class="art"')
    assert ".pl-cast" in APP_CSS


def test_labels_take_the_first_free_spot_or_stay_out():
    svg = _svg_fn()
    assert "firstFree(" in svg, "labels must be placed against the names already drawn"
    assert "taken.push" in svg
    assert re.search(r"if \(i < 0\) \{[\s\S]*?continue;", svg), "a crowded name is left out"
