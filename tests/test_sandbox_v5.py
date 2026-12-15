"""demo-v5 sandbox drawing (T3, S5 fixes 2, 3, 5): source pins on
static/js/sandbox.js, same convention as tests/test_sandbox_shade.py. The
data behind them is pinned through the API (apps/spaces/tests/
test_v5_growth.py); the drawing itself was checked in a phone-width browser.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")


def _draw_loop():
    m = re.search(r"for \(const real of order\) \{([\s\S]*?)\n  seenBadges = flaggedNow;", JS)
    assert m, "plan drawing loop not found"
    return m.group(1)


def test_small_plants_are_pins_not_inflated_footprints():
    loop = _draw_loop()
    # the inflated size is only the invisible tap target
    assert "const pin = p.sx > real.sx + 0.01 || p.sy > real.sy + 0.01;" in loop
    assert 'class="hit" rx="${p.sx / 2}"' in loop
    # the worked-soil footprint and the outline are the real size
    assert 'class="body" rx="${real.sx / 2}" ry="${real.sy / 2}"' in loop
    assert 'class="true-size" rx="${real.sx / 2}"' in loop
    assert 'class="pin"' in loop
    assert re.search(r"\.sbx \.pl ellipse\.hit \{[^}]*fill: transparent", CSS)


def test_young_plants_show_their_size_today():
    loop = _draw_loop()
    assert "const k = real.grow != null && !pin ? Math.max(real.grow, 0.2) : 1;" in loop
    assert 'class="grow-now"' in loop
    # the species drawing shrinks to the size it has today
    assert "const mw = Math.min(p.sx, p.sy) * 0.7 * k;" in loop


def test_plant_sheet_shows_growth_and_toxicity():
    m = re.search(r"async function openPlant\(uid\) \{([\s\S]*?)\n\}", JS)
    assert m
    body = m.group(1)
    assert "sheetData.growth" in body and 'class="grow-line"' in body
    assert "sheetData.plant.toxicity_note" in body and "sheetData.plant.toxic_label" in body
