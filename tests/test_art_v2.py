"""Plant art v2 rules: personality per species, real stages, readable thumbs.

Founder feedback: species of the same "rama" looked copy-pasted, growth
stages were the same skeleton with dots added, and the catalog drawings
were ~40 px specks. These checks pin the deterministic side of the fix;
the visual side is reviewed on docs/screenshots/plant-art-v2/.
"""

import itertools
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from functools import cache

import pytest
from art_raster import TOKEN_COLORS, color_grid

from saphi_art import STAGES, get_species, plant_svg, plant_thumb_svg, species_keys
from saphi_art.raster import ink_count, iou, rasterize

ALL = sorted(species_keys())
GROUND = {c.upper() for c in TOKEN_COLORS.values()}


def _body(svg: str) -> str:
    svg = re.sub(r"<title>.*?</title>", "", svg)
    return re.sub(r'aria-label="[^"]*"', "", svg)


@cache
def _dominant(key: str, stage: str = "flor") -> str:
    """Most-painted color of the drawing, ignoring the ground tokens."""
    counts = Counter(c.upper() for row in color_grid(plant_svg(key, stage)) for c in row if c)
    for color, _ in counts.most_common():
        if color not in GROUND:
            return color
    raise AssertionError(f"{key}: nothing painted")


def _rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _same_archetype_pairs():
    return [
        (a, b)
        for a, b in itertools.combinations(ALL, 2)
        if get_species(a).archetype == get_species(b).archetype
    ]


class TestPersonality:
    @pytest.mark.parametrize("stage", STAGES)
    def test_every_catalog_plant_renders_differently_at_every_stage(self, stage):
        bodies = {key: _body(plant_svg(key, stage)) for key in ALL}
        for a, b in itertools.combinations(ALL, 2):
            assert bodies[a] != bodies[b], f"{a} and {b} render identically at {stage}"

    @pytest.mark.parametrize(("a", "b"), _same_archetype_pairs(), ids=lambda k: k)
    def test_same_archetype_species_have_distinct_dominant_colors(self, a, b):
        ca, cb = _rgb(_dominant(a)), _rgb(_dominant(b))
        dist = math.dist(ca, cb)
        assert dist >= 20, f"{a} {ca} vs {b} {cb}: dominant colors too close ({dist:.0f})"

    def test_accent_mirrors_the_catalog_swatch(self):
        from apps.catalog.seed_data import PLANTS
        from apps.catalog.seed_data_ar import PLANTS_AR
        from apps.catalog.seed_data_nursery import PLANTS_NURSERY
        from apps.catalog.seed_data_v4 import PLANTS_V4
        from apps.catalog.seed_data_vivero import PLANTS_VIVERO

        seeds = PLANTS + PLANTS_AR + PLANTS_V4 + PLANTS_NURSERY + PLANTS_VIVERO
        by_sci = {p["scientific_name"]: p["color"] for p in seeds}
        for key in ALL:
            sp = get_species(key)
            assert sp.accent.upper() == by_sci[sp.sci].upper(), key


class TestStages:
    @pytest.mark.parametrize("key", ALL)
    def test_consecutive_stages_change_the_silhouette_or_paint(self, key):
        """No stage may be the previous one with a few dots added: either the
        silhouette moves (IoU < 0.85) or at least 60 cells change paint."""
        grids = {s: color_grid(plant_svg(key, s)) for s in STAGES}
        masks = {s: rasterize(plant_svg(key, s)) for s in STAGES}
        for prev, cur in itertools.pairwise(STAGES):
            changed = sum(
                1
                for ra, rb in zip(grids[prev], grids[cur], strict=True)
                for ca, cb in zip(ra, rb, strict=True)
                if ca != cb
            )
            score = iou(masks[prev], masks[cur])
            assert score < 0.85 or changed >= 60, (
                f"{key}: {prev} -> {cur} barely changes (IoU {score:.2f}, {changed} cells)"
            )

    @pytest.mark.parametrize("key", ALL)
    def test_juvenile_is_a_different_silhouette_from_the_adult(self, key):
        score = iou(rasterize(plant_svg(key, "crecimiento")), rasterize(plant_svg(key, "flor")))
        assert score < 0.8, f"{key}: crecimiento reads as the adult (IoU {score:.2f})"

    @pytest.mark.parametrize("key", [k for k in ALL if get_species(k).archetype == "tree"])
    def test_tree_sapling_sits_between_sprout_and_adult(self, key):
        ink = [ink_count(rasterize(plant_svg(key, s))) for s in ("brote", "crecimiento", "flor")]
        assert ink[0] < ink[1] < ink[2], f"{key}: no intermediate sapling ({ink})"


class TestThumbnail:
    @pytest.mark.parametrize("key", ALL)
    def test_thumbnail_is_square_and_at_least_72px(self, key):
        svg = plant_thumb_svg(key, "flor")
        root = ET.fromstring(svg)  # noqa: S314 - internal markup
        assert int(root.get("width")) >= 72
        assert root.get("width") == root.get("height")
        _, _, vw, vh = (float(v) for v in root.get("viewBox").split())
        assert vw == vh

    @pytest.mark.parametrize("key", ALL)
    def test_thumbnail_crops_to_the_plant(self, key):
        """The plant fills its thumbnail: the inked bounds cover most of the
        frame on the long axis, so small herbs are not specks."""
        mask = rasterize(plant_thumb_svg(key, "flor"), 60, 60)
        xs = [x for row in mask for x, v in enumerate(row) if v]
        ys = [y for y, row in enumerate(mask) for v in row if v]
        span = max(max(xs) - min(xs), max(ys) - min(ys))
        assert span >= 48, f"{key}: plant spans only {span}/60 of its thumbnail"

    @pytest.mark.parametrize("key", ALL)
    def test_thumbnail_is_deterministic_accessible_and_small(self, key):
        svg = plant_thumb_svg(key, "flor")
        assert svg == plant_thumb_svg(key, "flor")
        assert 'role="img"' in svg and "<title>" in svg
        assert len(svg.encode()) < 6144
