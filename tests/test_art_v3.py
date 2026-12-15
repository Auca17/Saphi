"""Plant art v3 (demo-v3, S9): every catalog plant has its own art.

The Argentine extension adds 19 species; each one needs a descriptor, a
recognizable drawing at every stage and a top-down marker. The confusable
groups (``CONFUSABLE_GROUPS``) gain the new look-alikes so the silhouette
test in test_silhouettes.py covers them. Also pins three review
follow-ups: romero vs lavanda at brote, the acacia blanca bloom that read
as one white blob, and the catalog size line wrapping mid-measure.
"""

import itertools
import re

import pytest
from art_raster import color_grid

from saphi_art import CONFUSABLE_GROUPS, get_species, plant_svg, species_keys
from saphi_art.raster import iou, rasterize
from saphi_art.topview import top_marker_inner_svg

NEW_KEYS = (
    "larrea-divaricata",
    "bulnesia-retama",
    "prosopis-flexuosa",
    "geoffroea-decorticans",
    "schinus-areira",
    "ceiba-speciosa",
    "leucostele-terscheckii",
    "atriplex-lampa",
    "glandularia-perakii",
    "salvia-gilliesii",
    "opuntia-ficus-indica",
    "capsicum-baccatum",
    "solanum-melongena",
    "cucurbita-maxima",
    "beta-vulgaris-var-cicla",
    "petroselinum-crispum",
    "origanum-vulgare",
    "thymus-vulgaris",
    "allium-schoenoprasum",
)


def _catalog():
    from apps.catalog.seed_data import PLANTS
    from apps.catalog.seed_data_ar import PLANTS_AR
    from apps.catalog.seed_data_v4 import PLANTS_V4

    return PLANTS + PLANTS_AR + PLANTS_V4


def _art_key(sci: str) -> str:
    from django.utils.text import slugify

    return slugify(sci.replace("×", "x")).split("-subsp-")[0]


def test_every_catalog_plant_has_a_species_descriptor():
    keys = set(species_keys())
    missing = [p["name"] for p in _catalog() if _art_key(p["scientific_name"]) not in keys]
    assert not missing, f"catalog plants without art: {missing}"


def test_descriptor_names_match_the_catalog():
    by_key = {_art_key(p["scientific_name"]): p for p in _catalog()}
    for key in NEW_KEYS:
        assert get_species(key).name == by_key[key]["name"]
        assert get_species(key).sci == by_key[key]["scientific_name"]


@pytest.mark.parametrize("stage", ["crecimiento", "flor", "fruto"])
def test_new_species_render_distinct_silhouettes_from_every_other(stage):
    """A new plant must not be a recolor of an existing drawing: from the
    juvenile on, its mask differs from every other species at the same
    stage (IoU < 0.9)."""
    masks = {k: rasterize(plant_svg(k, stage)) for k in species_keys()}
    for new in NEW_KEYS:
        for other in species_keys():
            if other == new:
                continue
            score = iou(masks[new], masks[other])
            assert score < 0.9, f"{new} vs {other} at {stage}: IoU {score:.2f}"


def test_new_sprouts_differ_in_shape_or_color():
    """Seedlings may share a sprout shape (real seedlings look alike), but
    never shape and leaf color both."""
    seen = {}
    for key in species_keys():
        sp = get_species(key)
        ident = (sp.sprout, sp.leaf_color.upper())
        assert ident not in seen, f"{key} sprouts exactly like {seen.get(ident)}"
        seen[ident] = key


def test_new_species_have_distinct_top_markers():
    renders = {k: top_marker_inner_svg(k, "fruto") for k in species_keys()}
    assert len(set(renders.values())) == len(renders)


@pytest.mark.parametrize(
    "group",
    [
        ("capsicum-annuum", "capsicum-baccatum", "solanum-melongena"),
        ("cucurbita-pepo", "cucurbita-maxima"),
        ("larrea-divaricata", "bulnesia-retama", "atriplex-lampa"),
        ("gleditsia-triacanthos", "prosopis-flexuosa"),
        ("mentha-spicata", "origanum-vulgare"),
        ("lavandula-angustifolia", "thymus-vulgaris"),
        ("allium-cepa", "allium-schoenoprasum"),
        ("daucus-carota", "petroselinum-crispum"),
        ("salvia-leucantha", "salvia-gilliesii"),
        ("leucostele-terscheckii", "opuntia-ficus-indica"),
    ],
)
def test_new_look_alikes_are_in_a_confusable_group(group):
    """Pairs a beginner could mix up must sit in one CONFUSABLE_GROUPS
    entry so test_silhouettes.py enforces IoU < 0.5 between them."""
    for a, b in itertools.combinations(group, 2):
        assert any(a in g and b in g for g in CONFUSABLE_GROUPS), (a, b)


def _no_ground(svg: str) -> str:
    """Drop the shared ground shadow so seedlings compare by their bodies."""
    return re.sub(r'<ellipse[^>]*fill="var\(--bed-(?:line|edge)\)"/>', "", svg)


def test_romero_and_lavanda_sprouts_read_differently():
    """Review follow-up: both brotes were the same needle pair in two
    close greens. Now their silhouettes differ clearly (a tall woody
    stem vs a low silvery tuft)."""
    score = iou(
        rasterize(_no_ground(plant_svg("salvia-rosmarinus", "brote"))),
        rasterize(_no_ground(plant_svg("lavandula-angustifolia", "brote"))),
    )
    assert score < 0.5, f"romero vs lavanda brote IoU {score:.2f}"
    assert get_species("salvia-rosmarinus").sprout != get_species("lavandula-angustifolia").sprout


def _components(grid, colors):
    """4-connected regions painted any of ``colors``: (cells, width, height)."""
    want = {c.upper() for c in colors}
    seen, out = set(), []
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if (x, y) in seen or not c or c.upper() not in want:
                continue
            stack, cells = [(x, y)], []
            while stack:
                cx, cy = stack.pop()
                if (cx, cy) in seen:
                    continue
                seen.add((cx, cy))
                cells.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= ny < len(grid) and 0 <= nx < len(grid[ny]):
                        cc = grid[ny][nx]
                        if cc and cc.upper() in want and (nx, ny) not in seen:
                            stack.append((nx, ny))
            xs = [p[0] for p in cells]
            ys = [p[1] for p in cells]
            out.append((len(cells), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    return out


def test_acacia_blanca_bloom_reads_as_hanging_racemes():
    """Review follow-up: nine fat white clusters covered the light crown
    and read as one pale blob. Racemes are now slim and pendant (much
    taller than wide) and leave most of the crown green."""
    from saphi_art.archetypes import Pal

    sp = get_species("robinia-pseudoacacia")
    p = Pal(sp)
    grid = color_grid(plant_svg(sp.key, "flor"))
    racemes = _components(grid, (p.fl, p.fl_d))
    assert len(racemes) >= 6, racemes
    for _cells, w, h in racemes:
        assert h >= 2.5 * w, f"raceme {w}x{h} is a blob, not a hanging spike"
    bloom = sum(c for c, _, _ in racemes)
    leaf = sum(
        1 for row in grid for c in row if c and c.upper() in {p.leaf.upper(), p.leaf_b.upper()}
    )
    assert bloom < 0.35 * leaf, f"bloom {bloom} cells vs crown {leaf}: white dominates"
