"""Hand-drawn shade in the sandbox (demo-v4 S7): source pins on
static/js/sandbox.js, same convention as tests/test_sandbox_offline.py.
The behaviour itself is pinned through the API (apps/spaces/tests/
test_shade_api.py) and the engine (saphi_rules/tests/test_shade_objects.py).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")


def _fn(name):
    m = re.search(rf"function {name}\([^)]*\) \{{([\s\S]*?)\n\}}", JS)
    assert m, f"{name} not found"
    return m.group(1)


def test_four_kinds_with_cloth_presets():
    for name in ("Pared", "Techo o alero", "Árbol del vecino", "Media sombra"):
        assert f'name: "{name}"' in JS
    assert "CLOTH_PCTS = [35, 50, 65, 80]" in JS


def test_cloth_copy_says_blocked_and_passed():
    """The % is the light the cloth blocks, and the copy says both halves."""
    assert "Frena el ${pct} % del sol y deja pasar el otro ${100 - pct} %" in JS


def test_beginner_hour_presets():
    for label in ("Mañana", "Siesta", "Tarde", "Todo el día"):
        assert f'["{label}",' in JS


def test_shade_is_reachable_from_the_add_sheet_and_details():
    assert 'data-act="shade-new"' in _fn("openCatalog")
    details = _fn("openDetails")
    assert "Ver sombras" in details and 'data-act="shade-new"' in details
    assert 'data-act="shadows"' in details  # the old switch still works


def test_shade_edits_are_blocked_while_offline():
    mut = re.search(r"MUTATING\s*=\s*new Set\(\[([^\]]*)\]\)", JS).group(1)
    for act in ("shade-add", "shade-hours", "shade-pct", "shade-remove"):
        assert f'"{act}"' in mut
    save = _fn("saveShade")
    assert save.index("offline()") < save.index("history.push")


def test_failed_shade_patch_rolls_back():
    save = _fn("saveShade")
    rollback = r"catch \(e\) \{[\s\S]*Object\.assign\(sh, before\)[\s\S]*history\.pop\(\)"
    assert re.search(rollback, save)


def test_undo_covers_shades():
    undo = JS.split("async function undo()", 1)[1].split("function updateUndoBtn", 1)[0]
    for t in ("shade-patch", "shade-created", "shade-removed"):
        assert f'h.t === "{t}"' in undo


def test_shades_draw_under_the_plants_and_hours_show_with_ver_sombras():
    svg = _fn("sandboxSVG")
    assert svg.index("shadeObjectsSVG(") < svg.index('class="pl')
    assert re.search(r"if \(prefs\.showShadows\) s \+= `<g class=\"sun-tags\">", svg)


def test_plant_sheet_shows_the_sun_at_its_spot():
    assert "sunHereHTML(uid)" in _fn("openPlant")
    assert "Le falta sol" in JS and "Le alcanza" in JS
