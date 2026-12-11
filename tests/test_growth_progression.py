"""Progressive growth and soil-line rules for the plant art.

A beginner watches each species grow brote -> crecimiento -> flor ->
fruto/cosecha. These raster checks pin what "grows" means visually:

- foliage area and height grow through the vegetative run
  (brote <= crecimiento <= flor), and the final stage never shrinks
  below mid-growth — the flor->fruto transition legitimately sheds bloom
  mass (madurez dries the flower, cosecha trades fronds for the bulb),
  so it is bounded against crecimiento, not flor;
- flower paint appears only from ``flor`` on, fruit/harvest paint only
  in the last stage (a species whose harvest *is* the foliage, like the
  lettuce rosette, simply has no separate fruit paint);
- no foliage ink below the soil line in any stage — the hero bug we
  already shipped once in the landing hero. Declared root shoulders
  (carrot shoulder, onion bulb) are the only parts allowed below, in
  the final stage only.

Grids come from the color rasterizer in ``tests/art_raster.py`` at the
native 120x150 cell size, so a cell row maps 1:1 to viewBox units and
``SOIL_Y`` is the soil line.
"""

import pytest
from art_raster import SOIL_Y, color_grid, count_color, top_row

from saphi_art import STAGES, get_species, plant_svg, species_keys

ALL = sorted(species_keys())

# Fruit shapes that live at/below the soil line by design.
ROOT_SHOULDER_SHAPES = ("root-shoulder", "bulb-shoulder")

# Sprouts that legitimately read taller than the crecimiento clump: a
# seedling stands on a stalk while the young rosette/clump hugs the soil.
# (allium and fragaria also suffer the below-soil bug — see below — so
# their true post-fix silhouette may still be lower than the sprout's.)
SPROUT_TALLER_THAN_CLUMP = (
    "allium-cepa",
    "fragaria-x-ananassa",
    "lavandula-angustifolia",
)

# BUG (documented in the PR): standalone plant_svg draws foliage below
# the soil line. Leaf fans anchored at y~SY with rotations past
# horizontal paint under the ground ellipses — e.g. archetypes.py:497
# (agapanthus fan -174..-6 deg), :519 (lettuce rosette incl. 0/180 deg),
# :481 (grass fan -168..-12), :657 (lavender cushion fan -174..-6),
# :639-642 (carrot/fennel fronds + pinnae), :377 (strawberry rosette),
# :764+ (zea-mays leaf edges), :547+ (zapallito vine). The patio scene
# masks this with its own clipPath (test_scene.py); catalog, plant-sheet
# and success art render unclipped. Each entry lists the broken stages.
UNDERGROUND_FOLIAGE = {
    "agapanthus-praecox": ("crecimiento", "flor", "fruto"),
    "allium-cepa": ("crecimiento", "flor", "fruto"),
    "cucurbita-pepo": ("crecimiento", "flor", "fruto"),
    "daucus-carota": ("crecimiento", "flor", "fruto"),
    "foeniculum-vulgare": ("crecimiento", "flor", "fruto"),
    "fragaria-x-ananassa": ("crecimiento", "flor", "fruto"),
    "lactuca-sativa": ("crecimiento", "flor", "fruto"),
    "lavandula-angustifolia": ("crecimiento", "flor", "fruto"),
    "nassella-tenuissima": ("crecimiento", "flor", "fruto"),
    "zea-mays": ("crecimiento", "flor", "fruto"),
}
BUG_REF = "underground foliage in plant_svg (PR bug note: archetypes leaf fans below SY)"


@pytest.fixture(scope="module")
def grids():
    """{(species_key, stage): color grid}, computed once per module run."""
    return {(key, stage): color_grid(plant_svg(key, stage)) for key in ALL for stage in STAGES}


def _foliage_colors(sp):
    return (sp.leaf_color, sp.flower_color, sp.fruit_color)


def _under_soil_cells(grid, *colors):
    """Cells painted ``colors`` strictly below the soil line."""
    want = {c.lower() for c in colors}
    return [
        (x, y)
        for y in range(SOIL_Y + 1, len(grid))
        for x, c in enumerate(grid[y])
        if c and c.lower() in want
    ]


class TestProgressiveGrowth:
    @pytest.mark.parametrize("key", ALL)
    def test_foliage_area_grows_through_flor(self, grids, key):
        """brote <= crecimiento <= flor: the vegetative run always gains
        leaf/bloom ink (flor->fruto shedding is checked separately)."""
        sp = get_species(key)
        areas = [count_color(grids[key, stage], *_foliage_colors(sp)) for stage in STAGES[:3]]
        for i, stage in enumerate(STAGES[1:3], 1):
            assert areas[i] > areas[i - 1], (
                f"{key}: {STAGES[i - 1]} -> {stage} gains no foliage "
                f"({areas[i - 1]} -> {areas[i]} cells)"
            )

    @pytest.mark.parametrize("key", ALL)
    def test_final_stage_keeps_the_growth(self, grids, key):
        """Harvest/maturity may shed the bloom but never below the
        crecimiento mass or the brote height — it must not read as a
        younger plant."""
        sp = get_species(key)
        areas = [count_color(grids[key, stage], *_foliage_colors(sp)) for stage in STAGES]
        tops = [top_row(grids[key, stage], *_foliage_colors(sp)) for stage in STAGES]
        assert areas[3] >= areas[1], (
            f"{key}/fruto: {areas[3]} foliage cells < crecimiento {areas[1]}"
        )
        assert tops[3] is not None and SOIL_Y - tops[3] >= SOIL_Y - tops[0], (
            f"{key}/fruto reads shorter than its own brote"
        )

    @pytest.mark.parametrize("key", ALL)
    def test_foliage_height_grows_through_flor(self, grids, key):
        """crecimiento <= flor always; brote <= crecimiento except the
        declared stalk-sprout species (see SPROUT_TALLER_THAN_CLUMP)."""
        sp = get_species(key)
        tops = [top_row(grids[key, stage], *_foliage_colors(sp)) for stage in STAGES[:3]]
        assert all(t is not None for t in tops), f"{key}: a stage has no foliage at all"
        heights = [SOIL_Y - t for t in tops]
        if key not in SPROUT_TALLER_THAN_CLUMP:
            assert heights[1] >= heights[0], (
                f"{key}: brote -> crecimiento gets shorter ({heights[0]} -> {heights[1]})"
            )
        assert heights[2] >= heights[1], (
            f"{key}: crecimiento -> flor loses height ({heights[1]} -> {heights[2]})"
        )

    @pytest.mark.parametrize("key", ALL)
    def test_flowers_wait_for_flor(self, grids, key):
        sp = get_species(key)
        if sp.flower_shape == "none" or sp.flower_color.lower() == sp.leaf_color.lower():
            pytest.skip("no separate flower paint to check")
        for stage in ("brote", "crecimiento"):
            assert count_color(grids[key, stage], sp.flower_color) == 0, (
                f"{key}/{stage}: flower paint visible before flor"
            )
        assert count_color(grids[key, "flor"], sp.flower_color) > 0, (
            f"{key}/flor: {sp.flower_shape} flower drawn without its color"
        )

    @pytest.mark.parametrize("key", ALL)
    def test_fruit_waits_for_the_last_stage(self, grids, key):
        """Fruit/harvest paint is final-stage only. (Not all final stages
        paint fruit at all — the lettuce harvest is the rosette itself —
        so the rule is only 'never before fruto'.)"""
        sp = get_species(key)
        if sp.fruit_shape == "none" or sp.fruit_color.lower() == sp.leaf_color.lower():
            pytest.skip("no separate fruit paint to check")
        for stage in ("brote", "crecimiento", "flor"):
            assert count_color(grids[key, stage], sp.fruit_color) == 0, (
                f"{key}/{stage}: fruit paint visible before fruto"
            )


def _under_soil_params():
    out = []
    for key in ALL:
        for stage in STAGES:
            marks = []
            if stage in UNDERGROUND_FOLIAGE.get(key, ()):
                marks.append(pytest.mark.xfail(strict=True, reason=BUG_REF))
            out.append(pytest.param(key, stage, marks=marks, id=f"{stage}-{key}"))
    return out


class TestNothingUnderground:
    @pytest.mark.parametrize(("key", "stage"), _under_soil_params())
    def test_no_foliage_below_the_soil_line(self, grids, key, stage):
        """Leaf/flower paint must stay above the soil. Fruit paint is
        exempt only at fruto and only for declared root shoulders."""
        sp = get_species(key)
        colors = [sp.leaf_color, sp.flower_color]
        if not (stage == "fruto" and sp.fruit_shape in ROOT_SHOULDER_SHAPES):
            colors.append(sp.fruit_color)
        cells = _under_soil_cells(grids[key, stage], *colors)
        assert not cells, f"{key}/{stage}: foliage {cells[:5]} below the soil line (y>{SOIL_Y})"
