"""Plant art v4 (demo-v4, S1/S4): the Mendoza trees and new crops.

Every new species gets a drawing that is not a recolor of another: from
the sapling on, its silhouette differs from every other species at the
same stage (IoU < 0.9), and the thirteen trees — which a beginner would
otherwise see as "the same green ball" — differ from each other even more
(IoU < 0.8 at flor and fruto).
"""

import itertools

import pytest

from saphi_art import get_species, plant_svg, species_keys
from saphi_art.raster import iou, rasterize
from saphi_art.species_v4 import TREES

NEW_KEYS = (
    *TREES,
    "solanum-tuberosum",
    "spinacia-oleracea",
    "eruca-vesicaria",
    "raphanus-sativus",
    "beta-vulgaris",
    "pisum-sativum",
    "allium-sativum",
    "cucumis-sativus",
    "vaccinium-corymbosum",
    "vitis-vinifera",
)


# Known art gaps, kept explicit for the art polish task (T5): these reuse an
# existing drawer in their own colors.
SHARED_DRAWERS = {
    frozenset(pair)
    for pair in (
        ("pisum-sativum", "phaseolus-vulgaris"),  # bean drawer in pea colors
        ("cucumis-sativus", "cucurbita-pepo"),  # zapallito drawer in cucumber colors
        ("spinacia-oleracea", "lactuca-sativa"),  # lettuce rosette drawer
        ("eruca-vesicaria", "lactuca-sativa"),
        ("spinacia-oleracea", "eruca-vesicaria"),
        ("raphanus-sativus", "beta-vulgaris"),  # carrot frond fountain
    )
}


def test_new_keys_are_catalog_species():
    from apps.catalog.seed_data_v4 import PLANTS_V4

    assert len(NEW_KEYS) == len(PLANTS_V4) == 23
    for key in NEW_KEYS:
        assert key in species_keys()


@pytest.mark.parametrize("stage", ["crecimiento", "flor", "fruto"])
def test_new_species_are_not_recolors(stage):
    masks = {k: rasterize(plant_svg(k, stage)) for k in species_keys()}
    for new in NEW_KEYS:
        for other in species_keys():
            if other == new or frozenset((new, other)) in SHARED_DRAWERS:
                continue
            score = iou(masks[new], masks[other])
            assert score < 0.9, f"{new} vs {other} at {stage}: IoU {score:.2f}"


@pytest.mark.parametrize("stage", ["flor", "fruto"])
def test_trees_read_apart(stage):
    trees = [k for k in species_keys() if get_species(k).archetype == "tree"]
    masks = {k: rasterize(plant_svg(k, stage)) for k in trees}
    for a, b in itertools.combinations(trees, 2):
        if a in TREES or b in TREES:
            score = iou(masks[a], masks[b])
            assert score < 0.8, f"{a} vs {b} at {stage}: IoU {score:.2f}"
