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
    assert "const pin = 2 * markerRadius(real.sx, scale) > real.sx + 0.01" in loop
    assert 'if (pin || k < 1) s += `<rect class="hit" ${plotAttrs(Math.max(p.sx,' in loop
    # the worked-soil footprint and the outline are the real size
    assert 'class="body" ${plotAttrs(real.sx * k, real.sy * k)}' in loop
    assert 'class="true-size" ${plotAttrs(real.sx, real.sy)}' in loop
    assert 'class="pin"' in loop
    assert re.search(r"\.sbx \.pl rect\.hit \{[^}]*fill: transparent", CSS)


def test_every_footprint_on_the_plan_is_a_square():
    # squares line up and read as a tidy bed; circles did not
    loop = _draw_loop()
    for cls in ("hit", "body", "grow-adult", "sel-ring", "breathe", "true-size"):
        assert f'<rect class="{cls}"' in loop, cls
        assert f'<ellipse class="{cls}"' not in loop, cls


def test_a_young_plant_shows_its_own_drawing_on_the_plan():
    # the catalog brings the grown one; a sprout must not be drawn with fruit
    assert "const ic = p.icon || c.icon;" in _draw_loop()


def test_the_owner_marks_the_stage_from_the_sheet():
    assert "¿Cómo está hoy?" in JS
    assert 'case "stage":' in JS and 'case "stage-wait":' in JS
    assert "Ya pasó un tiempo" in JS


def test_young_plants_show_their_size_today():
    loop = _draw_loop()
    assert "const k = pin ? 1 : sizeNow(real);" in loop
    # box and drawing shrink together; the adult size shows once selected
    assert "sx: 2 * markerRadius(real.sx, scale) * k" in loop
    assert "const row = plantRow(p.sx, p.sy, p.pot ? 1 : p.count," in loop
    assert "const mw = Math.min(row.cell * 0.84," in loop
    assert 'if (k < 1 && selected === p.uid) s += `<rect class="grow-adult"' in loop


def test_a_pot_is_a_rim_in_the_plants_own_proportions():
    loop = _draw_loop()
    assert "potSVG(p, p.sx, p.sy, px)" in loop and '<circle r="${R' not in loop
    assert 'data-act="pot-shape" data-v="round"' in JS
    assert 'data-act="pot-shape" data-v="rect"' in JS


def test_tall_plants_shade_the_plan_like_trees():
    assert "space.plants.filter(isTall)" in JS and 'kind: "tree", base: 0,' in JS
    assert "sunCasters().filter((sh) => isSolid(sh)" in JS


def test_the_sun_map_asks_where_the_plot_is():
    assert "¿En qué zona estás?" in JS and "${sunPlaceHTML()}" in JS


def test_plant_sheet_shows_growth_and_toxicity():
    m = re.search(r"async function openPlant\(uid\) \{([\s\S]*?)\n\}", JS)
    assert m
    body = m.group(1)
    assert "sheetData.growth" in body and 'class="grow-line"' in body
    assert "sheetData.plant.toxicity_note" in body and "sheetData.plant.toxic_label" in body
