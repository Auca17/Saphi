"""The second nursery round seen from above.

One row per plant in ``TOP``: a drawer and its numbers. The drawers reuse
the ones in ``topview`` (rings of leaves, a dome of leaves, two-colour
leaves); this module only adds the outlines nobody had needed yet.
"""

from saphi_art.descriptors import Species
from saphi_art.ink import WOOD, WOOD_D
from saphi_art.topview import (
    _C,
    _LEAF_LEN,
    _TOP_PATHS,
    _disc,
    _dome,
    _doubled,
    _rng,
    _shade,
    _spokes,
    _tiers,
    _tleaf,
)

_TOP_PATHS.update(
    {
        # a heart cut open to the rib; a violin; a banana-like blade; a hand
        # of five leaflets; a narrow stiff sword; a scalloped round leaf
        "monstera": "M0 0C-3-2-8-1-9-5L-4-6.4-9.6-8.4C-9.6-11-8-12.4-7-13L-3-10.6-5.6-15.4"
        "C-4-17.4-1.6-18.4 0-20C1.6-18.4 4-17.4 5.6-15.4L3-10.6 7-13C8-12.4 9.6-11 9.6-8.4"
        "L4-6.4 9-5C8-1 3-2 0 0Z",
        "fiddle": "M0 0C-3.4-1.6-3.6-4-3-6.4C-4.4-8.4-7-10-6.6-14C-6-17.6-3-18.6 0-19"
        "C3-18.6 6-17.6 6.6-14C7-10 4.4-8.4 3-6.4C3.6-4 3.4-1.6 0 0Z",
        "paddle": "M-.8 0L-.9-5C-5.2-8-5.6-18-3.8-22L0-25L3.8-22C5.6-18 5.2-8 .9-5L.8 0Z",
        "hand": "M0 0Q-5-.6-9-4.4Q-4.4-4.6 0 0ZM0 0Q-6-6-6-13Q-1.4-8 0 0ZM0 0Q-3-9 0-16Q3-9 0 0Z"
        "M0 0Q1.4-8 6-13Q6-6 0 0ZM0 0Q4.4-4.6 9-4.4Q5-.6 0 0Z",
        "sword": "M-1.8 0L-2-15Q-1.4-20 0-22Q1.4-20 2-15L1.8 0Z",
        "scallop": "M0 0C-3 .8-6-.6-6.6-3.4C-8.4-5-8-8-6.4-9C-6.2-11.4-3.6-12.8-2-12"
        "C-1-13.4 1-13.4 2-12C3.6-12.8 6.2-11.4 6.4-9C8-8 8.4-5 6.6-3.4C6-.6 3 .8 0 0Z",
    }
)
_LEAF_LEN.update(
    {"monstera": 20, "fiddle": 19, "paddle": 25, "hand": 16, "sword": 22, "scallop": 13}
)


def _palm_top(sp: Species) -> str:
    """Feather fronds radiating from a small green heart."""
    rings = ((9, 1, 31, 0.8), (7, 0, 25, 1.08))
    return _tiers(sp, "feathery", rings, under=5) + _disc(_C, _C, 2.6, "#C9D6A0")


def _spruce_top(sp: Species) -> str:
    """Whorls of stiff needles, paler towards the tip of the cone."""
    rings = ((15, 13, 31, 0.74), (13, 8, 25, 0.94), (10, 3, 18, 1.16), (6, 0, 9, 1.42))
    return _tiers(sp, "needle", rings, under=22)


def _fountain(sp: Species) -> str:
    """Nolina: thin leaves pouring from the crown over a woody foot."""
    u = _rng(sp.key, "fountain")
    return (
        _disc(_C, _C, 11, WOOD)
        + _spokes(30, 3, 31, _shade(sp.leaf_color, 0.78), 1.5, u, 5)
        + _spokes(24, 2, 25, sp.leaf_color, 1.5, u)
        + _spokes(12, 0, 14, _shade(sp.leaf_color, 1.3), 1.5, u, 9)
    )


def _horned_top(sp: Species) -> str:
    """Cow's horn: three-winged stems seen end-on, spines all around."""
    u = _rng(sp.key, "horn")
    out = ""
    for i, (x, y, s) in enumerate(((20, 22, 1.0), (44, 24, 0.94), (33, 45, 1.06))):
        for k in range(3):
            out += _tleaf(
                sp, "ovate", x, y, i * 40 + k * 120, s, _shade(sp.leaf_color, 0.9 + k * 0.1)
            )
        out += _disc(x, y, 3.4, _shade(sp.leaf_color, 1.2))
    spines = _spokes(22, 26, 31, "#C9B79A", 1.1, u)
    return _disc(_C, _C, 24, _shade(sp.leaf_color, 0.5)) + spines + out


def _swords(sp: Species) -> str:
    """Snake plant: stiff blades fanned out, each with a yellow edge."""
    rings = ((8, 2, 31, 0.92), (5, 1, 21, 1.12))
    return _doubled(sp, "sword", rings, "#D8CF62", sp.leaf_color, 7)


def _striped(sp: Species) -> str:
    """Spider plant: ribbons with a white stripe down the middle."""
    rings = ((11, 1, 31, 0.92), (7, 0, 20, 1.08))
    return _doubled(sp, "linear", rings, sp.leaf_color, "#F1F3DC", 8)


def _wiry(sp: Species) -> str:
    """Tall verbena: mostly bare stems over a few leaves at the ground."""
    u = _rng(sp.key, "wiry")
    return _tiers(sp, "lanceolate", ((9, 3, 22, 0.86), (6, 1, 14, 1.1)), under=9) + _spokes(
        11, 4, 30, _shade(sp.leaf_color, 0.72), 1.2, u
    )


def _needled(sp: Species) -> str:
    """Asparagus fern: wands bristling with fine needles."""
    return _tiers(sp, "feathery", ((11, 2, 31, 0.86), (8, 1, 21, 1.15)), under=10)


def _trunked(shape, rings, under):
    """An indoor tree: the leaves, with the trunk showing between them."""

    def draw(sp: Species) -> str:
        return _spokes(5, 0, 16, WOOD_D, 1.8, _rng(sp.key, "limb")) + _tiers(
            sp, shape, rings, under=under
        )

    return draw


def _d(shape, n, size, reach, under):
    return lambda sp: _dome(sp, shape, n, size, reach, under)


def _t(shape, *rings, under=0.0):
    return lambda sp: _tiers(sp, shape, rings, under=under)


def _two(shape, *rings, edge=None, inner=None, under=14):
    """Two-colour leaves: ``edge`` or ``inner`` replaces the leaf colour."""
    return lambda sp: _doubled(
        sp, shape, rings, edge or sp.leaf_color, inner or sp.leaf_color, under
    )


def _clubs_top(sp: Species) -> str:
    """Candle plant: the round ends of the joints, each with its tuft."""
    out = _disc(_C, _C, 23, _shade(sp.leaf_color, 0.5))
    for i, (x, y) in enumerate(((19, 21), (44, 19), (50, 40), (15, 43), (33, 52), (32, 32))):
        out += _disc(x, y, 9, _shade(sp.leaf_color, 0.86)) + _disc(x - 1, y - 1, 6.6, sp.leaf_color)
        for k in range(5):
            out += _tleaf(sp, "lanceolate", x, y, i * 31 + k * 72, 0.62, "#6F9A5C")
    return out


TOP = {
    "searsia-crenata": _d("trifoliate", 24, 1.05, 21, 22),
    "coprosma-repens": _d("round", 34, 0.58, 23, 23),
    "hypericum-calycinum": _t("ovate", (12, 14, 31, 0.8), (9, 7, 23, 1.0), (5, 1, 13, 1.2), under=19),
    "nerium-oleander": _t("linear", (15, 8, 31, 0.78), (12, 4, 25, 1.0), (7, 0, 15, 1.22), under=15),
    "pittosporum-tobira": _d("spoon", 26, 0.72, 20, 22),
    "gardenia-jasminoides": _t("ovate", (9, 12, 31, 0.86), (7, 6, 23, 1.05), (5, 0, 13, 1.3), under=20),
    "hebe-speciosa": _d("ovate", 26, 0.76, 20, 20),
    "euryops-chrysanthemoides": _d("lobed", 16, 0.88, 20, 20),
    "buddleja-madagascariensis": _t("lanceolate", (11, 13, 31, 0.8), (8, 6, 22, 1.02), (5, 0, 13, 1.24), under=17),
    "euphorbia-pulcherrima": _t("ovate-serrate", (7, 10, 31, 0.8), (6, 4, 23, 1.04), under=15),
    "salvia-greggii": _d("lanceolate", 32, 0.6, 23, 17),
    "salvia-guaranitica": _t("ovate-serrate", (9, 13, 31, 0.8), (7, 7, 23, 1.0), (4, 1, 13, 1.2), under=18),
    "salvia-splendens": _t("heart", (7, 11, 31, 0.86), (5, 5, 21, 1.06), (3, 0, 11, 1.3), under=17),
    "verbena-bonariensis": _wiry,
    "achillea-millefolium": _t("feathery", (11, 4, 31, 0.86), (9, 2, 23, 1.1), under=14),
    "symphyotrichum-novi-belgii": _d("lanceolate", 24, 0.82, 20, 17),
    "xerochrysum-bracteatum": _t("lanceolate", (12, 8, 31, 0.8), (9, 3, 23, 1.0), (5, 0, 13, 1.24), under=13),
    "tagetes-patula": _d("feathery", 18, 0.74, 18, 20),
    "coleus-scutellarioides": _two("ovate-serrate", (8, 13, 31, 1.0), (6, 6, 21, 1.0), (4, 0, 12, 1.1), edge="#A9CF4A", under=18),
    "iresine-herbstii": _two("round", (8, 13, 31, 0.9), (6, 6, 21, 1.0), (4, 0, 12, 1.1), inner="#EFE58A", under=18),
    "impatiens-hawkeri": _t("lanceolate", (10, 12, 31, 0.9), (8, 6, 23, 1.1), (5, 0, 13, 1.35), under=19),
    "begonia-x-benariensis": _t("heart", (6, 11, 31, 0.84), (5, 4, 22, 1.1), under=15),
    "begonia-x-semperflorens-cultorum": _d("round", 20, 0.86, 20, 21),
    "pelargonium-x-hortorum": _two("scallop", (7, 11, 31, 1.0), (4, 2, 18, 1.1), inner="#8A5A34", under=18),
    "stachys-byzantina": _t("ovate", (9, 9, 31, 0.86), (7, 4, 22, 1.04), (4, 0, 13, 1.25), under=12),
    "jacobaea-maritima": _t("runcinate", (10, 5, 31, 0.92), (8, 2, 22, 1.08), (5, 0, 13, 1.25), under=12),
    "dianthus-caryophyllus": _t("needle", (22, 9, 30, 0.8), (16, 5, 22, 1.0), (9, 0, 13, 1.25), under=17),
    "lobularia-maritima": _d("needle", 40, 0.5, 24, 22),
    "gazania-rigens": _t("linear", (13, 4, 31, 0.82), (10, 2, 23, 1.04), (5, 0, 13, 1.25), under=8),
    "arctotis-x-hybrida": _t("runcinate", (9, 6, 31, 0.86), (7, 3, 22, 1.04), (4, 0, 12, 1.22), under=10),
    "dimorphotheca-ecklonis": _d("spoon", 30, 0.6, 22, 21),
    "ajuga-reptans": _t("spoon", (10, 11, 31, 0.9), (8, 5, 22, 1.12), (5, 0, 13, 1.35), under=16),
    "farfugium-japonicum": _t("scallop", (6, 10, 31, 0.82), (5, 3, 21, 1.08), under=14),
    "mimosa-pudica": _t("feathery", (9, 9, 31, 0.86), (7, 3, 21, 1.1), under=10),
    "asparagus-aethiopicus": _needled,
    "chlorophytum-comosum": _striped,
    "zephyranthes-candida": _t("needle", (16, 3, 30, 0.82), (12, 2, 22, 1.05), (6, 0, 12, 1.3), under=7),
    "cymbidium-sp": _t("strap", (9, 2, 31, 0.84), (7, 1, 24, 1.06), under=6),
    "beschorneria-yuccoides": _t("lanceolate", (9, 2, 31, 0.8), (7, 1, 24, 1.0), (5, 0, 15, 1.25), under=9),
    "petunia-x-hybrida": _d("ovate", 30, 0.64, 22, 21),
    "lantana-montevidensis": _d("ovate-serrate", 26, 0.72, 21, 20),
    "phyla-nodiflora": _d("ovate", 40, 0.48, 24, 23),
    "dichondra-repens": _d("scallop", 26, 0.64, 24, 24),
    "hedera-helix": _d("lobed", 17, 0.88, 21, 21),
    "pelargonium-peltatum": _d("lobed", 16, 0.9, 19, 17),
    "ipomoea-batatas": _d("heart", 16, 1.05, 19, 18),
    "epipremnum-aureum": _two("heart", (6, 11, 31, 0.88), (5, 5, 22, 1.0), (3, 0, 14, 1.1), inner="#D9DE7C", under=15),
    "curio-articulatus": _clubs_top,
    "drosanthemum-floribundum": _d("linear", 60, 0.42, 25, 21),
    "phedimus-spurius": _two("round", (11, 14, 31, 1.0), (7, 7, 22, 1.0), (4, 0, 13, 1.1), edge="#C2505A", under=20),
    "oxalis-triangularis": _d("trifoliate", 30, 0.86, 22, 20),
    "selaginella-kraussiana": _d("feathery", 24, 0.74, 21, 23),
    "phoenix-roebelenii": _t("feathery", (11, 1, 31, 0.84), (8, 0, 24, 1.12), under=4),
    "aloe-vera": _t("lanceolate", (8, 2, 31, 0.84), (6, 1, 22, 1.08), (4, 0, 13, 1.3), under=8),
    "dracaena-trifasciata": _swords,
    "kalanchoe-blossfeldiana": _t("scallop", (8, 11, 31, 0.84), (6, 5, 22, 1.08), (4, 0, 12, 1.3), under=17),
    "euphorbia-grandicornis": _horned_top,
    "ficus-altissima": _two("ovate", (7, 9, 31, 0.92), (5, 3, 21, 1.05), edge="#C9D65A", under=13),
    "ficus-lyrata": _trunked("fiddle", ((6, 8, 31, 0.84), (5, 2, 22, 1.08)), 10),
    "ficus-benjamina": _d("ovate", 34, 0.62, 23, 21),
    "pachira-aquatica": _trunked("hand", ((6, 14, 31, 0.84), (5, 5, 21, 1.08)), 9),
    "picea-pungens": _spruce_top,
    "archontophoenix-cunninghamiana": _palm_top,
    "beaucarnea-recurvata": _fountain,
    "strelitzia-nicolai": _t("paddle", (6, 3, 31, 0.86), (4, 1, 23, 1.1), under=6),
    "monstera-deliciosa": _t("monstera", (6, 9, 31, 0.86), (3, 1, 19, 1.14), under=10),
}  # fmt: skip
