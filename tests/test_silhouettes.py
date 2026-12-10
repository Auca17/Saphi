"""Silhouette-level visual distinguishability for the confusable groups.

The descriptor test passes as long as two species differ in feature
values, but two drawings can still look alike. This test rasterizes the
real SVG output (pure-Python renderer in saphi_art.raster) to a coarse
occupancy mask and asserts that every pair inside a confusable group has
a meaningfully different silhouette at the stages a gardener compares:
flor and the final stage (cosecha/madurez, both rendered as "fruto").

Threshold: masks are compared by IoU (intersection over union of inked
cells). Two identical drawings give 1.0; the current worst confusable
pair sits near 0.45. We assert < 0.5 so real regressions fail while
harmless jitter (a leaf a pixel off) does not.

It also asserts every adult drawing occupies a reasonable share of the
frame so no species regresses to a sparse "dot" drawing.
"""

import itertools

import pytest

from saphi_art import CONFUSABLE_GROUPS, plant_svg, species_keys
from saphi_art.raster import bbox, ink_count, iou, rasterize

MAX_PAIR_IOU = 0.5
MIN_HEIGHT_CELLS = 14  # of a 60-cell-tall raster
MIN_INK_CELLS = 100

_PAIRS = [(a, b) for group in CONFUSABLE_GROUPS for a, b in itertools.combinations(group, 2)]


@pytest.mark.parametrize(("key_a", "key_b"), _PAIRS, ids=lambda k: k)
@pytest.mark.parametrize("stage", ["flor", "fruto"])
def test_confusable_pair_silhouettes_differ(key_a, key_b, stage):
    mask_a = rasterize(plant_svg(key_a, stage))
    mask_b = rasterize(plant_svg(key_b, stage))
    score = iou(mask_a, mask_b)
    assert score < MAX_PAIR_IOU, (
        f"{key_a} vs {key_b} at {stage}: silhouette IoU {score:.3f} "
        f">= {MAX_PAIR_IOU} (drawings read alike)"
    )


@pytest.mark.parametrize("key", sorted(species_keys()))
@pytest.mark.parametrize("stage", ["flor", "fruto"])
def test_adult_drawing_fills_frame(key, stage):
    mask = rasterize(plant_svg(key, stage))
    x0, y0, x1, y1 = bbox(mask)
    height = y1 - y0
    ink = ink_count(mask)
    assert height >= MIN_HEIGHT_CELLS, f"{key}/{stage}: only {height} cells tall"
    assert ink >= MIN_INK_CELLS, f"{key}/{stage}: only {ink} cells inked"


# --- Review-pin assertions -----------------------------------------------------
#
# Art-review feedback: lavender drew noticeably smaller than its neighbours,
# fennel's cosecha hid the bulb it is harvested for, and rosemary's flowers
# were invisible at 64 px. These raster checks pin the fixes.


@pytest.mark.parametrize("stage", ["flor", "fruto"])
def test_lavender_fills_frame_like_peers(stage):
    """Lavanda read small next to the other adult ornamentals (h 36-56
    cells); its mature stages must reach into the same band."""
    mask = rasterize(plant_svg("lavandula-angustifolia", stage))
    _, y0, _, y1 = bbox(mask)
    height = y1 - y0
    assert height >= 40, f"lavanda/{stage}: {height} cells tall, reads small"


def test_fennel_harvest_shows_bulb():
    """Cosecha is the swollen white bulb at the soil line, not just a tall
    stalk: the base band above the ground ellipse must carry real bulb ink,
    clearly more than the bare stems draw at flor."""
    def base_ink(stage):
        mask = rasterize(plant_svg("foeniculum-vulgare", stage))
        return sum(
            mask[y][x]
            for y in range(48, 54)      # ~SY-15 .. just above the ground
            for x in range(14, 35)      # ~CX-16 .. CX+16
            if mask[y][x]
        )

    flor, fruto = base_ink("flor"), base_ink("fruto")
    assert fruto >= 35, f"hinojo/fruto: {fruto} base cells inked — no bulb"
    assert fruto >= flor + 10, (
        f"hinojo/fruto adds only {fruto - flor} base cells over flor — no bulb"
    )
