"""demo-v5 art review: more personality per species, maize first.

The founder found the maize "medio raro": stiff spears on a pole, an ear
that read as a leaf, and a plan marker that was the same six-point star
as onion and agapanthus. These checks pin what makes corn read as corn:
from above, a long two-ranked spray of narrow blades around a straw
tassel; from the side, blades that arch over and droop, a branched
tassel, and husked ears with silk.
"""

import math

import pytest
from art_raster import color_grid, count_color

from saphi_art import get_species, plant_svg
from saphi_art.raster import iou, rasterize
from saphi_art.topview import TOP_D, top_marker_inner_svg

MAIZE = "zea-mays"


def _top(key, stage="fruto", size=48):
    svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(key, stage)}</svg>'
    return rasterize(svg, width=size, height=size)


def _ring_runs(mask, frac):
    """Separate ink runs met walking a circle of radius ``frac`` of the box."""
    n = len(mask)
    c, r = (n - 1) / 2, frac * n / 2
    samples = []
    for i in range(360):
        a = math.radians(i)
        x, y = round(c + r * math.cos(a)), round(c + r * math.sin(a))
        samples.append(bool(mask[y][x]))
    return sum(1 for i in range(360) if samples[i] and not samples[i - 1])


class TestMaizeTopView:
    def test_blades_reach_the_rim_as_separate_spokes(self):
        # a corn plant from above is a spray of long narrow blades, not a
        # six-point star: many distinct spokes still apart near the rim
        assert _ring_runs(_top(MAIZE, size=96), 0.8) >= 8

    def test_tassel_sits_in_the_center_while_flowering(self):
        sp = get_species(MAIZE)
        svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(MAIZE, "flor")}</svg>'
        grid = color_grid(svg, width=64, height=64)
        center = [row[26:38] for row in grid[26:38]]
        assert count_color(center, sp.flower_color) >= 6

    @pytest.mark.parametrize("other", ["allium-cepa", "agapanthus-praecox", "allium-sativum"])
    def test_reads_apart_from_other_strap_leaved_plants(self, other):
        # same bar as the confusable groups (tests/test_topview.py)
        assert iou(_top(MAIZE), _top(other)) < 0.5


class TestMaizeSideView:
    def test_ear_shows_its_silk(self):
        from saphi_art.species_v4 import MAIZE_SILK

        assert MAIZE_SILK in plant_svg(MAIZE, "fruto")
        assert MAIZE_SILK in plant_svg(MAIZE, "flor")  # silk emerges at flowering

    def test_blades_arch_out_wide(self):
        # long arching blades make corn as wide as it is tall in the frame
        mask = rasterize(plant_svg(MAIZE, "fruto"), width=120, height=150)
        cols = [x for x in range(120) if any(row[x] for row in mask)]
        assert max(cols) - min(cols) >= 84

    def test_tassel_is_branched(self):
        sp = get_species(MAIZE)
        grid = color_grid(plant_svg(MAIZE, "flor"))
        top_band = grid[:24]
        xs = [x for row in top_band for x, c in enumerate(row) if c == sp.flower_color]
        assert xs and max(xs) - min(xs) >= 14
