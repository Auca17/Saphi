"""Per-archetype wind motion profiles: every species moves like its real self.

The reviewer's frame captures showed zanahoria (feathery fronds) frozen
while shrubs swayed, and lechuga (a low heavy rosette) jelly-swaying as a
rigid body. Motion is therefore driven by a profile per archetype —
stiff woody shrub, flexible herb, feathery fronds, grass blades, heavy
rosette, tree crown — with amplitude/frequency/secondary-motion params,
plus leaf-shape/habit overrides for species that break the archetype
rule (carrot is veg-root but its fronds are feathery).
"""

import re

import pytest

from saphi_art import get_species, plant_svg, species_keys
from saphi_art.descriptors import ARCHETYPES
from saphi_art.motion import ARCHETYPE_MOTION, MOTION_PROFILES, motion_profile

ALL = list(species_keys())


def test_every_archetype_has_a_motion_profile():
    assert set(ARCHETYPES) <= set(ARCHETYPE_MOTION)
    for archetype, profile_key in ARCHETYPE_MOTION.items():
        assert profile_key in MOTION_PROFILES, f"{archetype} -> missing {profile_key}"


@pytest.mark.parametrize("key", ALL)
def test_every_species_gets_a_profile(key):
    profile = motion_profile(get_species(key))
    assert profile in MOTION_PROFILES.values()


@pytest.mark.parametrize(
    ("key", "profile"),
    [
        ("daucus-carota", "feathery-fronds"),
        ("foeniculum-vulgare", "feathery-fronds"),
        ("nassella-tenuissima", "grass-blades"),
        ("lactuca-sativa", "heavy-rosette"),
        ("fragaria-x-ananassa", "heavy-rosette"),
        ("salvia-rosmarinus", "stiff-shrub"),
        ("lavandula-angustifolia", "flexible-herb"),
        ("solanum-lycopersicum", "flexible-herb"),
        ("erythrina-crista-galli", "tree-crown"),
        ("zea-mays", "flexible-herb"),
    ],
)
def test_species_move_like_their_real_selves(key, profile):
    assert motion_profile(get_species(key)).key == profile


def test_flexibility_ordering():
    """Grasses/feathery flutter most, rosettes and tree trunks least."""
    order = {m.key: m.order for m in MOTION_PROFILES.values()}
    assert order["grass-blades"] > order["flexible-herb"]
    assert order["feathery-fronds"] > order["flexible-herb"]
    assert order["flexible-herb"] > order["stiff-shrub"]
    assert order["stiff-shrub"] > order["heavy-rosette"]
    assert order["heavy-rosette"] >= order["tree-crown"]


def test_rosette_keeps_its_base_still():
    """Lechuga: the heavy head stays planted — base sway is near zero and
    the tips carry the motion instead (tipped ripple, not a body sway)."""
    rosette = motion_profile(get_species("lactuca-sativa"))
    shrub = motion_profile(get_species("salvia-rosmarinus"))
    assert rosette.sway_deg < shrub.sway_deg
    assert rosette.tip_deg > rosette.sway_deg  # motion lives on the leaf tips


def test_feathery_fronds_flutter_faster():
    """Zanahoria was dead-still (median diff 0.5 vs romero 8.9): feathery
    profiles need more amplitude AND more frequency than a woody shrub."""
    feather = motion_profile(get_species("daucus-carota"))
    shrub = motion_profile(get_species("salvia-rosmarinus"))
    assert feather.sway_deg > shrub.sway_deg
    assert feather.sway_dur < shrub.sway_dur
    assert feather.tip_deg > shrub.tip_deg


def test_grass_ripples_as_a_wave():
    assert motion_profile(get_species("nassella-tenuissima")).tip_mode == "wave"


def test_tip_layer_present_for_fluttery_species():
    """Plants whose bodies carry tip groups emit the t-phase classes."""
    for key in ("daucus-carota", "nassella-tenuissima", "lactuca-sativa"):
        svg = plant_svg(key, "fruto")
        assert re.search(r'class="t\d+[abc]"', svg), f"{key}: no leaf-tip groups"


@pytest.mark.parametrize("key", ALL)
def test_reduced_motion_stops_every_layer(key):
    svg = plant_svg(key, "flor")
    m = re.search(r"prefers-reduced-motion:reduce\)\{([^}]*)\}", svg)
    assert m
    block = m.group(1)
    for cls in (".w", ".v", ".g", ".t"):
        assert cls in block, f"{key}: {cls} keeps animating under reduced-motion"


def test_root_vegetable_leaves_stay_above_the_soil():
    """Carrot fronds were drawn nearly horizontal, so their pinnae and the
    wind sway pushed foliage below the soil line, over the orange root.
    Fronds now fan symmetrically around the vertical (0 = straight up)."""
    import re

    from saphi_art.archetypes import SY
    from saphi_art.render import plant_svg

    for stage in ("crecimiento", "flor", "fruto"):
        svg = plant_svg("daucus-carota", stage)
        # leaf transforms are translate(x y)rotate(a)scale(s) anchored at the soil line
        leaf_rot = [
            float(m.group(2))
            for m in re.finditer(r"translate\([0-9.]+ ([0-9.]+)\)rotate\((-?[0-9.]+)\)scale", svg)
            if SY - 3 <= float(m.group(1)) <= SY
        ]
        assert len(leaf_rot) >= 9, (stage, leaf_rot)
        # every frond points upward, at least 20 degrees above horizontal
        assert all(abs(a) <= 70 for a in leaf_rot), (stage, leaf_rot)
