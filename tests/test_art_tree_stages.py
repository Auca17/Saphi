"""Tree stages: ``crecimiento`` is a staked plantín, never the adult shrunk.

The old art drew a tree's crecimiento as the adult body at 72% (a
STAGE_SCALE shortcut), so the beginner saw a twig jump straight to a
miniature adult. These raster checks compare the public SVGs: the young
tree must not match any uniform shrink of the adult around the stem base,
and it must carry well under half the adult's ink (thin trunk, few twigs,
small crown).
"""

import pytest

from saphi_art import get_species, plant_svg, species_keys
from saphi_art.raster import ink_count, iou, rasterize

TREES = [k for k in species_keys() if get_species(k).archetype == "tree"]


def _shrunk(svg: str, s: float) -> str:
    """The same drawing scaled by ``s`` around the stem base (60, 136)."""
    head, rest = svg.split(">", 1)
    body = rest.rsplit("</svg>", 1)[0]
    return f'{head}><g transform="translate(60 136)scale({s})translate(-60 -136)">{body}</g></svg>'


@pytest.mark.parametrize("key", TREES)
def test_crecimiento_is_not_the_adult_shrunk(key):
    young = rasterize(plant_svg(key, "crecimiento"))
    adult = plant_svg(key, "flor")
    best = max(iou(young, rasterize(_shrunk(adult, s))) for s in (0.6, 0.72, 0.85))
    assert best < 0.5, f"{key}: crecimiento matches a shrunken adult (IoU {best:.3f})"


@pytest.mark.parametrize("key", TREES)
def test_sapling_is_lighter_than_the_adult(key):
    young = ink_count(rasterize(plant_svg(key, "crecimiento")))
    adult = ink_count(rasterize(plant_svg(key, "flor")))
    assert young < 0.5 * adult, f"{key}: sapling ink {young} vs adult {adult}"
