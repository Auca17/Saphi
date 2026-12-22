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
from art_raster import color_grid, count_color, paint_overlap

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


def _top_grid(key, stage="fruto"):
    svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(key, stage)}</svg>'
    return color_grid(svg, width=64, height=64)


SCAFFOLD = "#6A4129"


class TestTreePlanSignatures:
    """From above the trees used to be the same lumpy disc. Each crown
    form now carries what a gardener sees looking down on it."""

    @pytest.mark.parametrize("key", ["prunus-persica", "prunus-armeniaca", "olea-europaea"])
    def test_open_crowns_show_their_limbs(self, key):
        # orchard peaches and apricots are pruned open in the middle (en
        # vaso); an olive's old wood shows between its clumps
        middle = [row[18:46] for row in _top_grid(key)[18:46]]
        assert count_color(middle, SCAFFOLD) >= 12

    def test_closed_crowns_stay_closed(self):
        middle = [row[18:46] for row in _top_grid("prunus-domestica")[18:46]]
        assert count_color(middle, SCAFFOLD) == 0

    def test_olive_flashes_silver(self):
        silver = "#" + "".join(
            f"{round(v + (255 - v) * 0.55):02X}"
            for v in (
                int(get_species("olea-europaea").leaf_color[i : i + 2], 16) for i in (1, 3, 5)
            )
        )
        assert count_color(_top_grid("olea-europaea"), silver) >= 6

    def test_pepper_tree_spills_hanging_fronds(self):
        assert _ring_runs(_top("schinus-areira", size=96), 0.9) >= 5

    def test_jacaranda_blooms_all_over(self):
        sp = get_species("jacaranda-mimosifolia")
        assert count_color(_top_grid(sp.key, "flor"), sp.flower_color) >= 1.6 * count_color(
            _top_grid("melia-azedarach", "flor"), get_species("melia-azedarach").flower_color
        )


class TestCropPersonality:
    @pytest.mark.parametrize("stage", ["crecimiento", "flor"])
    def test_potato_is_a_leafy_mound_not_a_fan_of_sticks(self, stage):
        from saphi_art.raster import bbox, ink_count

        mask = rasterize(plant_svg("solanum-tuberosum", stage))
        x0, y0, x1, y1 = bbox(mask)
        assert ink_count(mask) / ((x1 - x0 + 1) * (y1 - y0 + 1)) >= 0.45

    @pytest.mark.parametrize("key", ["cucurbita-pepo", "solanum-tuberosum"])
    def test_bush_crops_grow_evenly_around_their_center(self, key):
        # the zapallito used to fan out to one side of its own footprint
        mask = _top(key, "crecimiento", 64)
        cells = [(x, y) for y, row in enumerate(mask) for x, v in enumerate(row) if v]
        cx = sum(x for x, _ in cells) / len(cells)
        cy = sum(y for _, y in cells) / len(cells)
        assert math.hypot(cx - 31.5, cy - 31.5) < 3

    def test_zapallito_fruit_grows_on_the_plant_not_on_the_soil(self):
        plant = _top("cucurbita-pepo", "crecimiento", 64)
        ripe = _top("cucurbita-pepo", "fruto", 64)
        loose = sum(
            1 for a, b in zip(plant, ripe, strict=True) for p, r in zip(a, b, strict=True) if r > p
        )
        assert loose < 0.05 * sum(map(sum, plant))

    def test_potato_harvest_shows_several_small_tubers(self):
        # it used to be one huge ball in the middle of the plant
        from saphi_art.topview import top_marker_parts

        acc = top_marker_parts("solanum-tuberosum")["acc"]
        assert acc["fruto"].count("<ellipse") >= 4
        assert "<ellipse" not in acc["flor"]

    @pytest.mark.parametrize("other", ["cucurbita-maxima", "cucumis-sativus", "solanum-melongena"])
    def test_zapallito_reads_apart_from_its_relatives(self, other):
        def paint(key):
            svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(key, "fruto")}</svg>'
            return color_grid(svg, width=48, height=48)

        assert paint_overlap(paint("cucurbita-pepo"), paint(other)) < 0.5
