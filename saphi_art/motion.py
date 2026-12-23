"""Per-archetype wind motion profiles: how each plant moves in the wind.

Review finding (motion pass): a single ±1.5° body sway made every species
look alike — feathery carrot fronds read as frozen while a heavy lettuce
rosette wobbled like jelly. Each species now resolves to one profile
through its descriptor (archetype first; leaf shape / habit override for
species that break the archetype rule — a carrot is ``veg-root`` but its
fronds are feathery, a strawberry is ``perennial`` but sits in a rosette).

Layers (render.py turns the parameters into keyframes):

- ``.w{k}`` whole-body sway around the stem base (``sway_deg/sway_dur``)
- ``.v{k}`` heads/crowns trailing the stems — secondary motion
  (``head_deg``, delayed by ``head_lag``)
- ``.t{k}a/.t{k}b/.t{k}c`` leaf-tip flutter, phase-staggered across the
  drawing (``tip_deg/tip_dur``; ``tip_mode`` "rotate" | "wave" = skewX)
- ``.g{k}`` the occasional gust (``gust_deg``, period ~``gust_dur``+jitter)

``order`` ranks flexibility for the motion QA amplitude table:
grasses/feathery > herbs > shrubs > rosettes/tree trunks.
"""

from dataclasses import dataclass

from saphi_art.descriptors import Species


@dataclass(frozen=True)
class MotionProfile:
    key: str
    order: int  # flexibility rank (bigger = moves more)
    sway_deg: float  # whole-body sway amplitude
    sway_dur: float  # sway period before per-species jitter (s)
    head_deg: float  # secondary motion on the bloom/crown layer
    head_lag: float  # extra delay so heads trail the stems (s)
    tip_deg: float  # leaf-tip flutter amplitude (deg)
    tip_dur: float  # tip flutter period (s)
    tip_mode: str  # "rotate" | "wave" (skewX ripple) | "" (no tip layer)
    gust_deg: float  # gust peak rotation
    gust_dur: float  # gust cycle base period (s)


MOTION_PROFILES = {
    m.key: m
    for m in (
        # grasses ripple blade by blade — a traveling wave across the clump
        MotionProfile("grass-blades", 6, 2.6, 2.4, 3.4, 0.5, 5.0, 1.6, "wave", 5.0, 8.0),
        # feathery fronds (carrot, fennel): fast, light, visibly fluttering
        MotionProfile("feathery-fronds", 5, 3.3, 1.6, 4.0, 0.45, 5.8, 1.0, "rotate", 5.0, 8.0),
        # soft green herbs and vines bend easily
        MotionProfile("flexible-herb", 4, 2.0, 3.0, 2.8, 0.5, 2.4, 2.1, "rotate", 3.8, 8.0),
        # woody shrubs barely yield; flower heads still trail a little
        MotionProfile("stiff-shrub", 3, 1.0, 4.0, 1.6, 0.5, 1.0, 3.0, "rotate", 2.0, 8.0),
        # a lettuce/strawberry rosette is low and heavy: base stays still,
        # only the outer leaf tips ripple slightly
        MotionProfile("heavy-rosette", 2, 0.4, 4.4, 0.9, 0.4, 2.8, 2.2, "rotate", 1.2, 8.0),
        # tree trunks don't sway — the crown does the moving, lagging behind
        MotionProfile("tree-crown", 1, 0.6, 4.6, 2.2, 0.7, 0.0, 0.0, "", 1.6, 8.0),
    )
}

ARCHETYPE_MOTION = {
    "tree": "tree-crown",
    "shrub": "stiff-shrub",
    "grass": "grass-blades",
    "veg-leaf": "heavy-rosette",
    "bulb-strap": "flexible-herb",
    "perennial": "flexible-herb",
    "climber": "flexible-herb",
    "aromatic": "flexible-herb",
    "veg-bush": "flexible-herb",
    "veg-vine": "flexible-herb",
    "veg-root": "flexible-herb",
    "tall-crop": "flexible-herb",
    # a cactus column or pad stack barely yields; flowers still nod a little
    "cactus": "tree-crown",
    "succulent": "heavy-rosette",
    "palm": "tree-crown",
}


def motion_profile(sp: Species) -> MotionProfile:
    """The wind profile a species moves with.

    Leaf shape and habit beat the archetype: feathery foliage flutters
    whatever the skeleton is, and a rosette sits heavy on the soil.
    """
    if sp.leaf_shape == "feathery":
        return MOTION_PROFILES["feathery-fronds"]
    if sp.habit == "rosette":
        return MOTION_PROFILES["heavy-rosette"]
    return MOTION_PROFILES[ARCHETYPE_MOTION[sp.archetype]]


# Archetypes whose drawings wrap leaves in tip groups — the only species
# that need the .t{k}a/b/c keyframes (keeps shrub/tree/etc. payloads lean).
def species_uses_tips(sp: Species) -> bool:
    if sp.archetype in ("grass", "bulb-strap", "veg-leaf", "veg-root"):
        return True
    if sp.archetype == "perennial" and sp.habit == "rosette":
        return True
    return sp.archetype == "aromatic" and sp.leaf_shape == "feathery"
