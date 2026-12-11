"""Signup success: the seedling really grows — brote > crecimiento > flor >
fruto layers crossfade in over ~1.4 s instead of the adult tomato merely
stretching with scaleY. The animation lives on the swapped-in nodes so it
replays every time HTMX renders the success block. Reduced motion goes
straight to the fruiting stage."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "templates/waitlist/_signup_success.html").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")


def test_success_shows_every_growth_stage():
    for stage in ("brote", "crecimiento", "flor", "fruto"):
        assert f'"{stage}"' in TPL, f"success art misses stage {stage}"


def test_stages_are_stacked_layers():
    assert "sg-seq" in TPL
    assert len(re.findall(r'class="sg sg\d"', TPL)) == 4
    assert re.search(r"\.sg[^{]*\{[^}]*position:\s*absolute", CSS)


def test_layers_crossfade_in_order():
    for layer in ("sg2", "sg3", "sg4"):
        m = re.search(
            rf"\.{layer}[^{{]*\{{[^}}]*animation:\s*sg-in\s+([\d.]+)s\s+([\d.]+)s", CSS
        )
        assert m, f"{layer} never fades in"


def test_sequence_lands_near_1_4_seconds():
    """Last layer finishes ≈1.4 s after the success state swaps in."""
    ends = []
    for layer in ("sg2", "sg3", "sg4"):
        m = re.search(
            rf"\.{layer}[^{{]*\{{[^}}]*animation:\s*sg-in\s+([\d.]+)s\s+([\d.]+)s", CSS
        )
        assert m, f"{layer} never fades in"
        ends.append(float(m.group(1)) + float(m.group(2)))
    assert 1.2 <= max(ends) <= 1.6, f"growth takes {max(ends)}s"
    assert sorted(ends) == ends  # layers fade in order


def test_adult_fades_in_last():
    """fruto (sg4) is the top, last-to-arrive layer."""
    fruto_layer = re.search(r'class="sg sg4"[^>]*>\s*\{% plant_art "[^"]+" "fruto"', TPL)
    assert fruto_layer


def test_reduced_motion_shows_the_final_stage():
    blocks = re.findall(
        r"prefers-reduced-motion:\s*reduce\s*\)\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", CSS
    )
    sg = next((b for b in blocks if ".sg" in b), None)
    assert sg, "no reduced-motion rule for the growth layers"
    assert re.search(r"\.sg1,\s*\.sg2,\s*\.sg3\s*\{[^}]*opacity:\s*0", sg)
    assert re.search(r"\.sg4[^{]*\{[^}]*animation:\s*none", sg)


def test_no_stretch_keyframe_left():
    assert "s-grow" not in CSS
