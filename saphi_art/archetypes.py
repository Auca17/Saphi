"""Archetype skeletons: how a plant's body is built per growth stage.

Canvas conventions: viewBox 0 0 120 150, soil line at SY, plant centered
on CX. Adults fill the cell (top near y 10-40); ``crecimiento`` is the
same body at ~72% with less foliage — growth reads as fullness, never as
a shrunken dot. ``brote`` is a species-specific seedling (real cotyledon
or first-leaf morphology), drawn big enough to recognize. Flowers appear
at ``flor``; fruits/seed heads at ``fruto`` (harvest for edibles, mature
form for ornamentals).
"""

import math
import zlib

from saphi_art.parts import N, flower, fruit, leaf, limbs, mass, shade

CX = 60
SY = 136
STEM = "var(--forest)"
WOOD = "var(--soil)"


def _rng(sp, stage):
    """Deterministic jitter stream: leaf placement varies per species/stage."""
    x = zlib.crc32(f"{sp.key}:{stage}".encode())

    def u(a: float = 0.0, b: float = 1.0) -> float:
        nonlocal x
        x = (x * 1103515245 + 12345) % 2**31
        return a + (b - a) * x / 2**31

    return u


def _t(tip, i, inner):
    """Wrap a leaf in its phase-staggered tip-flutter group (a/b/c), so the
    leaf tips ripple around their own base while the plant body stays put."""
    return f'<g class="{tip}{"abc"[i % 3]}">{inner}</g>' if tip else inner


def _stem(x1, y1, x2, y2, w=2.4, color=STEM):
    return (
        f'<path d="M{N(x1)} {N(y1)} {N(x2)} {N(y2)}" '
        f'stroke="{color}" fill="none" stroke-width="{w}"/>'
    )


def _blooms(sp, stage, points, s=1.0, cls=""):
    """Flowers at flor, fruit/dry markers at fruto, on the given anchors.
    ``cls`` wraps the cluster so the head can lag the stems in the wind."""
    if stage == "flor":
        body = "".join(flower(sp.flower_shape, sp.flower_color, x, y, s) for x, y in points)
    elif stage == "fruto":
        body = "".join(fruit(sp.fruit_shape, sp.fruit_color, x, y, s) for x, y in points)
    else:
        return ""
    return f'<g class="{cls}">{body}</g>' if cls else body


# --- Seedlings ---------------------------------------------------------------
#
# Each sprout kind mirrors real first-leaf morphology so a beginner can
# already tell species apart at "brote". All fill roughly the lower half
# of the cell (SY-45 .. SY), never a dot.


def _spr_needle_pair(sp):
    return (
        _stem(CX, SY, CX, SY - 18, 2)
        + leaf("needle", sp.leaf_color, CX, SY - 16, -30, 1.2)
        + leaf("needle", sp.leaf_color, CX, SY - 16, 30, 1.2)
        + leaf("needle", sp.leaf_color, CX, SY - 20, -6, 1.0)
        + leaf("needle", sp.leaf_color, CX, SY - 8, 55, 0.8)
    )


def _spr_strap(sp):
    return leaf("strap", sp.leaf_color, CX, SY, -8, 1.5) + leaf(
        "strap", sp.leaf_color, CX + 5, SY, 14, 0.9
    )


def _spr_strap_clump(sp):
    return "".join(
        leaf("strap", sp.leaf_color, CX, SY, a, s)
        for a, s in ((-28, 1.0), (-9, 1.25), (10, 1.15), (30, 0.9))
    )


def _spr_blade(sp):
    return leaf("linear", sp.leaf_color, CX, SY, -5, 1.9) + leaf(
        "linear", sp.leaf_color, CX + 4, SY, 34, 1.1
    )


def _spr_thread_tuft(sp):
    d = "".join(
        f"M{CX} {SY}q{N(dx * 0.4)} {N(-12 - i * 2)} {N(dx)} {N(-24 - i * 3)}"
        for i, dx in enumerate((-11, -6, 0, 6, 11))
    )
    return f'<path d="{d}" stroke="{sp.leaf_color}" fill="none" stroke-width="1"/>'


def _spr_kidney(sp):
    return (
        f'<path d="M{CX} {SY}C{CX - 1} {SY - 8} {CX + 6} {SY - 12} {CX + 4} {SY - 19}" '
        f'stroke="{STEM}" fill="none" stroke-width="2.4"/>'
        + leaf("round", sp.leaf_color, CX + 3, SY - 17, -85, 1.2)
        + leaf("round", sp.leaf_color, CX + 6, SY - 17, 55, 1.2)
    )


def _spr_oval(sp):
    return (
        _stem(CX, SY, CX, SY - 13, 2.6)
        + leaf("ovate", sp.leaf_color, CX - 2, SY - 12, -78, 1.25)
        + leaf("ovate", sp.leaf_color, CX + 2, SY - 12, 78, 1.25)
        + leaf("lobed", sp.leaf_color, CX, SY - 14, -10, 0.55)
    )


def _spr_narrow_true(sp):
    return (
        _stem(CX, SY, CX, SY - 18, 2)
        + leaf("linear", sp.leaf_color, CX - 1, SY - 15, -74, 0.75)
        + leaf("linear", sp.leaf_color, CX + 1, SY - 15, 74, 0.75)
        + leaf("ovate-serrate", sp.leaf_color, CX, SY - 18, -12, 0.6)
        + leaf("ovate-serrate", sp.leaf_color, CX, SY - 18, 30, 0.5)
    )


def _spr_feathery(sp):
    return (
        leaf("feathery", sp.leaf_color, CX, SY, -34, 1.0)
        + leaf("feathery", sp.leaf_color, CX, SY, 34, 1.0)
        + leaf("feathery", sp.leaf_color, CX, SY, -4, 0.8)
    )


def _spr_rosette(sp):
    return "".join(
        leaf("round", sp.leaf_color, CX, SY - 2, a, s)
        for a, s in ((-70, 0.75), (-35, 0.8), (0, 0.7), (35, 0.8), (70, 0.75))
    )


def _spr_pair(sp):
    s = min(1.15, sp.height_ratio * 1.2 + 0.35)
    return (
        _stem(CX, SY, CX, SY - 15, 2.2)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 13, -64, s)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 13, 64, s)
    )


def _spr_square_pair(sp):
    return (
        _stem(CX, SY, CX, SY - 17, 3.4)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 7, -68, 0.6)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 7, 68, 0.6)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 15, -62, 0.75)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 15, 62, 0.75)
    )


def _spr_tendril(sp):
    return (
        _stem(CX, SY, CX - 2, SY - 20, 2)
        + leaf(sp.leaf_shape, sp.leaf_color, CX - 2, SY - 16, -62, 0.85)
        + leaf(sp.leaf_shape, sp.leaf_color, CX - 2, SY - 16, 58, 0.85)
        + f'<path d="M{CX - 2} {SY - 20}q5 -3 3 -8q-2 -5 -7 -2" '
        f'stroke="{STEM}" fill="none" stroke-width="1.1"/>'
    )


def _spr_twig(sp):
    return (
        _stem(CX, SY, CX + 3, SY - 24, 2.6, WOOD)
        + leaf(sp.leaf_shape, sp.leaf_color, CX + 3, SY - 22, -35, 0.9)
        + leaf(sp.leaf_shape, sp.leaf_color, CX + 2, SY - 11, 45, 0.9)
    )


def _spr_trifoliate(sp):
    return (
        _stem(CX, SY, CX - 9, SY - 19, 1.4)
        + _stem(CX, SY, CX + 8, SY - 17, 1.4)
        + leaf("trifoliate", sp.leaf_color, CX - 9, SY - 19, -25, 1.0)
        + leaf("trifoliate", sp.leaf_color, CX + 8, SY - 17, 25, 1.0)
    )


SPROUT_DRAW = {
    "needle-pair": _spr_needle_pair,
    "strap": _spr_strap,
    "strap-clump": _spr_strap_clump,
    "blade": _spr_blade,
    "thread-tuft": _spr_thread_tuft,
    "kidney": _spr_kidney,
    "oval": _spr_oval,
    "narrow-true": _spr_narrow_true,
    "feathery": _spr_feathery,
    "rosette": _spr_rosette,
    "pair": _spr_pair,
    "square-pair": _spr_square_pair,
    "tendril": _spr_tendril,
    "twig": _spr_twig,
    "trifoliate": _spr_trifoliate,
}


def sprout(sp):
    """Species-specific seedling drawn from its ``sprout`` descriptor."""
    return SPROUT_DRAW[sp.sprout](sp)


# --- Trees --------------------------------------------------------------------
#
# A tree never jumps from twig to adult: ``crecimiento`` is its own staked
# plantín (thin whip, a few twigs, a small crown) and ``flor``/``fruto`` are
# the full adult. Wood is filled (``limbs``) so it stays under the crown;
# the crown is a two-tone ``mass`` inside the lagging wind group.

STAKE = "#B08B5E"
BARK = "#4F3524"
_CREST = (  # ceibo: a fat keel standing up between two flaring wing petals
    "M0 0C-4-3-4-10 0-13 1-9 2-4 0 0ZM1-2C5-3 8-7 8-11 5-9 3-6 1-2Z"
    "M-1-4C-5-5-8-9-7-13-4-10-2-8-1-4Z"
)
_LONG_POD = "M0 0c-4 6 2 12-2 20l2 1c4-8-2-14 2-21z"  # gleditsia: long twisted pod


def _stake(top, x=CX + 6):
    """Nursery stake with one tie back to the trunk: reads 'young tree'."""
    return (
        f'<path d="M{N(x)} {SY}V{N(top)}M{N(x)} {N(top + 7)}H{CX}" '
        f'stroke="{STAKE}" fill="none" stroke-width="1.5"/>'
    )


def _at(path, color, pts, s, ang=0):
    body = "".join(
        f'<path d="{path}" transform="translate({N(x)} {N(y)})rotate({ang})scale({N(s)})"/>'
        for x, y in pts
    )
    return f'<g fill="{color}">{body}</g>'


def _ceibo(sp, stage, cls):
    """Twisted leaning trunk, open spreading crown, crested red racemes."""
    lc = sp.leaf_color
    if stage == "crecimiento":
        return (
            _stake(SY - 44, CX + 7)
            + limbs(
                WOOD,
                (CX, SY, CX - 6, SY - 50, 4, 1.8, -4),
                (CX - 3, SY - 32, CX - 18, SY - 44, 2.2, 1, 1),
                (CX - 5, SY - 42, CX + 6, SY - 54, 2, 1, -1),
            )
            + f'<g class="{cls}">'
            + mass(lc, [(CX - 19, SY - 46, 9, 5), (CX - 6, SY - 55, 9, 6), (CX + 7, SY - 55, 7, 5)])
            + leaf("trifoliate", lc, CX - 26, SY - 46, -60, 0.9)
            + leaf("trifoliate", lc, CX + 13, SY - 56, 55, 0.9)
            + "</g>"
        )
    out = [
        limbs(
            WOOD,
            (CX + 2, SY, CX - 3, SY - 24, 11, 8, -5),
            (CX - 3, SY - 23, CX, SY - 42, 8, 6, 5),
            (CX - 1, SY - 38, CX - 30, SY - 64, 5.5, 2, 4),
            (CX, SY - 41, CX + 3, SY - 80, 5.5, 2.4, -4),
            (CX, SY - 39, CX + 31, SY - 63, 5, 2, -4),
        ),
        f'<path d="M{CX + 4} {SY - 2}q-7-10-3-22 5-8 0-17" stroke="{BARK}" fill="none"'
        f' stroke-width="1.2"/>',
    ]
    crown = [
        mass(
            lc,
            [
                (CX - 31, SY - 66, 16, 9),
                (CX - 15, SY - 77, 15, 10),
                (CX + 2, SY - 84, 18, 11),
                (CX + 18, SY - 76, 15, 10),
                (CX + 33, SY - 65, 15, 9),
            ],
        ),
        leaf("trifoliate", lc, CX - 46, SY - 66, -70, 1.0),
        leaf("trifoliate", lc, CX + 47, SY - 64, 70, 1.0),
    ]
    if stage == "flor":
        pts = [
            (CX - 36, SY - 70),
            (CX - 18, SY - 83),
            (CX + 2, SY - 91),
            (CX + 20, SY - 82),
            (CX + 37, SY - 69),
            (CX + 9, SY - 72),
            (CX - 9, SY - 71),
        ]
        crown.append(_at(_CREST, sp.flower_color, pts, 1.2))
    elif stage == "fruto":
        pts = [(CX - 32, SY - 58), (CX - 14, SY - 68), (CX + 4, SY - 74), (CX + 19, SY - 67), (CX + 34, SY - 57)]
        crown.append("".join(fruit("pod", sp.fruit_color, x, y, 1.15, 165) for x, y in pts))
    out.append(f'<g class="{cls}">{"".join(crown)}</g>')
    return "".join(out)


def _thorns(y0, y1):
    """Gleditsia's branched trunk thorns between heights y0 and y1."""
    d = "".join(
        f"M{CX + s * 3} {N(y)}l{s * 6}-3m{-s * 3} 1.5 {s}-4"
        for s, y in zip((-1, 1, -1, 1), (y0, y0 + (y1 - y0) / 3, y0 + 2 * (y1 - y0) / 3, y1), strict=True)
    )
    return f'<path d="{d}" stroke="{BARK}" fill="none" stroke-width="1.2"/>'


def _gleditsia(sp, stage, cls):
    """Tall straight trunk with thorns, wide airy umbrella, long dark pods."""
    lc = sp.leaf_color
    if stage == "crecimiento":
        return (
            _stake(SY - 52)
            + limbs(
                WOOD,
                (CX, SY, CX, SY - 70, 3.2, 1.3),
                (CX, SY - 54, CX - 14, SY - 66, 1.8, 0.9),
                (CX, SY - 58, CX + 13, SY - 70, 1.8, 0.9),
            )
            + _thorns(SY - 18, SY - 42)
            + f'<g class="{cls}">'
            + "".join(
                leaf("pinnate", lc, x, y, a, 0.85)
                for x, y, a in (
                    (CX - 7, SY - 60, -60),
                    (CX - 14, SY - 66, -100),
                    (CX + 7, SY - 64, 60),
                    (CX + 13, SY - 70, 100),
                    (CX, SY - 70, -8),
                )
            )
            + "</g>"
        )
    out = [
        limbs(
            WOOD,
            (CX, SY, CX, SY - 64, 8, 5),
            (CX, SY - 58, CX - 30, SY - 92, 4.5, 1.6, 4),
            (CX, SY - 61, CX + 31, SY - 94, 4.5, 1.6, -4),
            (CX, SY - 63, CX + 2, SY - 102, 4, 1.8, 2),
        ),
        _thorns(SY - 16, SY - 50),
    ]
    crown = [
        mass(
            lc,
            [
                (CX - 35, SY - 93, 13, 6.5),
                (CX - 17, SY - 103, 15, 8),
                (CX + 4, SY - 108, 16, 8),
                (CX + 24, SY - 102, 15, 8),
                (CX + 39, SY - 92, 12, 6.5),
            ],
        ),
        "".join(
            leaf("pinnate", lc, x, y, a, 0.95)
            for x, y, a in (
                (CX - 40, SY - 90, -150),
                (CX - 20, SY - 98, 170),
                (CX + 8, SY - 103, -170),
                (CX + 28, SY - 97, 160),
                (CX + 44, SY - 90, 150),
            )
        ),
    ]
    if stage == "fruto":
        pts = [(CX - 34, SY - 89), (CX - 16, SY - 97), (CX + 4, SY - 101), (CX + 24, SY - 96), (CX + 40, SY - 88)]
        crown.append(_at(_LONG_POD, sp.fruit_color, pts, 1.35))
    out.append(f'<g class="{cls}">{"".join(crown)}</g>')
    return "".join(out)


def _robinia(sp, stage, cls):
    """Furrowed trunk, dense rounded crown, hanging white racemes."""
    lc = sp.leaf_color
    if stage == "crecimiento":
        return (
            _stake(SY - 34)
            + limbs(
                WOOD,
                (CX, SY, CX + 1, SY - 44, 3.4, 1.8),
                (CX + 1, SY - 38, CX - 8, SY - 48, 1.8, 0.9),
                (CX + 1, SY - 40, CX + 10, SY - 49, 1.8, 0.9),
            )
            + f'<g class="{cls}">'
            + mass(lc, [(CX - 8, SY - 47, 7, 6), (CX + 10, SY - 48, 7, 6), (CX + 1, SY - 54, 10, 9)])
            + leaf("pinnate", lc, CX - 13, SY - 50, -75, 0.6)
            + leaf("pinnate", lc, CX + 15, SY - 51, 75, 0.6)
            + "</g>"
        )
    out = [
        limbs(
            WOOD,
            (CX, SY, CX, SY - 56, 9, 5.5),
            (CX, SY - 50, CX - 18, SY - 76, 4.5, 2, 3),
            (CX, SY - 52, CX + 18, SY - 78, 4.5, 2, -3),
        ),
        f'<path d="M{CX - 1.5} {SY - 3}v-40M{CX + 2} {SY - 9}v-36" stroke="{BARK}" fill="none"'
        f' stroke-width="1"/>',
    ]
    crown = [
        mass(
            lc,
            [
                (CX, SY - 76, 26, 17),
                (CX - 19, SY - 88, 15, 14),
                (CX + 19, SY - 88, 15, 14),
                (CX - 10, SY - 104, 16, 13),
                (CX + 12, SY - 104, 15, 13),
                (CX + 1, SY - 116, 12, 9),
                (CX - 27, SY - 72, 10, 9),
                (CX + 27, SY - 72, 10, 9),
            ],
        )
    ]
    if stage == "flor":
        pts = [
            (CX - 21, SY - 98),
            (CX + 4, SY - 110),
            (CX + 21, SY - 96),
            (CX - 8, SY - 86),
            (CX + 12, SY - 80),
            (CX - 28, SY - 74),
            (CX + 29, SY - 74),
        ]
        crown.append("".join(flower("raceme", sp.flower_color, x, y, 1.1) for x, y in pts))
    elif stage == "fruto":
        pts = [(CX - 24, SY - 66), (CX - 8, SY - 62), (CX + 9, SY - 62), (CX + 25, SY - 66), (CX + 2, SY - 84)]
        crown.append("".join(fruit("pod", sp.fruit_color, x, y, 1.2, 172) for x, y in pts))
    out.append(f'<g class="{cls}">{"".join(crown)}</g>')
    return "".join(out)


_TREES = {"spread": _ceibo, "airy": _gleditsia, "round": _robinia}


def tree(sp, stage, sc, cls, tip=""):
    return _TREES[sp.crown](sp, stage, cls)


# --- Shrubs and herbs ---------------------------------------------------------


def shrub(sp, stage, sc, cls, tip=""):
    h = 92 * sp.height_ratio * sc
    top = SY - h
    rng = _rng(sp, stage)
    out = [
        _stem(CX, SY, CX - 12, top + h * 0.4, 3, WOOD),
        _stem(CX, SY, CX, top + h * 0.28, 3.2, WOOD),
        _stem(CX, SY, CX + 12, top + h * 0.42, 3, WOOD),
        _stem(CX - 12, top + h * 0.4, CX - 15, top + h * 0.1, 2, WOOD),
        _stem(CX + 12, top + h * 0.42, CX + 15, top + h * 0.12, 2, WOOD),
    ]
    n_leaves, ls = (24, 0.85) if sp.leaf_shape == "needle" else (12, 0.95)
    blob_w, blob_h = 22 * sp.height_ratio**0.5 * (sc * 0.7 + 0.3), h * 0.58
    for i in range(n_leaves):
        a = i * math.tau / n_leaves + rng(-0.2, 0.2)
        x = CX + blob_w * math.cos(a) * rng(0.45, 1)
        y = top + blob_h * 0.35 + blob_h * 0.55 * math.sin(a) * rng(0.5, 1)
        out.append(
            leaf(sp.leaf_shape, sp.leaf_color, x, y, math.degrees(a) - 90 + rng(-15, 15), ls)
        )
    if sp.flower_shape == "mophead":
        anchors = [(CX - 15, top + 4), (CX + 13, top + 9), (CX, top - 2)]
        out.append(_blooms(sp, stage, anchors, s=1.5, cls=cls))
    elif sp.flower_shape == "cup":  # azalea: cups packed over the foliage
        anchors = [
            (CX - 16, top + 12),
            (CX + 15, top + 14),
            (CX - 1, top + 4),
            (CX + rng(-18, 18), top + rng(18, 26)),
        ]
        out.append(_blooms(sp, stage, anchors, s=1.05, cls=cls))
    elif sp.flower_shape == "star":  # rosemary: small blue stars along stems
        pts = [
            (CX - 12, top + h * 0.34),
            (CX - 14, top + h * 0.18),
            (CX - 15, top + h * 0.06),
            (CX - 11, top + h * 0.5),
            (CX, top + h * 0.22),
            (CX - 1, top + h * 0.08),
            (CX + 1, top + h * 0.44),
            (CX + 13, top + h * 0.36),
            (CX + 14, top + h * 0.2),
            (CX + 15, top + h * 0.08),
        ]
        out.append(_blooms(sp, stage, pts, s=0.75, cls=cls))
    else:
        anchors = [
            (CX - blob_w * 0.7, top + blob_h * 0.35),
            (CX + blob_w * 0.7, top + blob_h * 0.4),
            (CX, top + blob_h * 0.1),
        ]
        out.append(_blooms(sp, stage, anchors, cls=cls))
    return "".join(out)


def perennial(sp, stage, sc, cls, tip=""):
    if sp.habit == "rosette":  # strawberry: low trifoliate rosette on a mound
        out = [f'<ellipse cx="{CX}" cy="{SY - 7}" rx="13" ry="6" fill="{sp.leaf_color}"/>']
        out += [
            _t(
                tip,
                i,
                leaf(
                    sp.leaf_shape,
                    sp.leaf_color,
                    CX + math.sin(math.radians(a)) * 9,
                    SY - 8 - 3 * math.cos(math.radians(a)),
                    a,
                    1.9,
                ),
            )
            for i, a in enumerate((-58, -35, -12, 12, 35, 58))
        ]
        anchors = [(CX - 16, SY - 22), (CX + 15, SY - 21), (CX + 1, SY - 29)]
        if stage == "flor":
            out.append(_blooms(sp, stage, anchors, s=0.85, cls=cls))
        elif stage == "fruto":
            out.append("".join(fruit("berry", sp.fruit_color, x, y, 1.0) for x, y in anchors))
            out.append(fruit("runner", sp.fruit_color, CX + 5, SY - 7, 0.9))
        return "".join(out)
    # Salvia leucantha: arching velvety stems, lanceolate leaves, curved spikes
    h = 95 * sp.height_ratio * sc
    out = []
    tips = []
    for dx, sway in ((-26, -8), (-9, -2), (8, 3), (26, 9)):
        tip_x = CX + dx + sway * 2
        tip_y = SY - h + abs(dx) * 0.55
        out.append(
            f'<path d="M{CX} {SY}Q{CX + dx} {N(SY - h * 0.6)} {N(tip_x)} {N(tip_y)}" '
            f'stroke="{STEM}" fill="none" stroke-width="2.2"/>'
        )
        tips.append((tip_x, tip_y))
        for t in (0.35, 0.62, 0.88):
            x = CX + (tip_x - CX) * t + dx * 0.1
            y = SY + (tip_y - SY) * t
            side = -1 if dx <= 0 else 1
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, side * 55, 1.15))
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, -side * 55, 0.85))
    out.append(_blooms(sp, stage, tips, s=1.15, cls=cls))
    return "".join(out)


def _bean(sp, stage, sc, cls):
    """Chaucha: a vine twining up a tall pole, trifoliate leaves, green pods."""
    h = 104 * sp.height_ratio * sc
    lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.78)
    turns = max(4, round(h / 13))
    step = h / turns
    vine = f"M{CX} {SY}" + "".join(
        f"Q{CX + (9 if k % 2 else -9)} {N(SY - step * (k + 0.5))} {CX} {N(SY - step * (k + 1))}"
        for k in range(turns)
    )
    out = [
        f'<path d="M{CX} {SY + 1}V{N(SY - 112 * sp.height_ratio)}" stroke="{STAKE}"'
        f' fill="none" stroke-width="2.4"/>',
        f'<path d="{vine}" stroke="{STEM}" fill="none" stroke-width="1.6"/>',
    ]
    nodes = []
    for k in range(turns):
        side = -1 if k % 2 == 0 else 1
        nodes.append((CX + side * 5, SY - step * (k + 0.5), side))
    for x, y, side in nodes:
        out.append(leaf("trifoliate", lc if side < 0 else dk, x, y, side * 62, 1.4))
    if stage == "flor":
        out.append(
            f'<g class="{cls}">'
            + "".join(flower("pea", sp.flower_color, x + side * 9, y + 4, 0.8) for x, y, side in nodes[1::2])
            + "</g>"
        )
    elif stage == "fruto":
        out.append(
            "".join(fruit("pod", sp.fruit_color, x + side * 7, y + 9, 1.3, 180 - side * 12) for x, y, side in nodes[1:])
        )
    return "".join(out)


def climber(sp, stage, sc, cls, tip=""):
    if sp.fruit_shape == "pod":
        return _bean(sp, stage, sc, cls)
    h = 92 * sp.height_ratio * sc
    top = SY - h
    out = [  # passionflower: a lattice trellis behind the vine
        f'<path d="M40 {SY}V{SY - 112}M80 {SY}V{SY - 112}M40 {SY - 12}L80 {SY - 52}'
        f"M80 {SY - 12}L40 {SY - 52}M40 {SY - 52}L80 {SY - 92}M80 {SY - 52}L40 {SY - 92}"
        f'M40 {SY - 92}L60 {SY - 112}M80 {SY - 92}L60 {SY - 112}" stroke="{STAKE}" fill="none"'
        f' stroke-width="1.4"/>',
        f'<path d="M{CX} {SY}C{CX - 24} {N(SY - h * 0.3)} {CX + 20} {N(SY - h * 0.55)} '
        f'{CX - 6} {N(SY - h * 0.8)}Q{CX - 16} {N(top + 6)} {CX - 4} {N(top)}" '
        f'stroke="{STEM}" fill="none" stroke-width="2.4"/>',
    ]
    nodes = [
        (CX - 14, SY - h * 0.3, -60),
        (CX + 12, SY - h * 0.5, 55),
        (CX - 10, SY - h * 0.72, -65),
        (CX - 5, top + 4, -30),
        (CX + 6, SY - h * 0.62, 70),
        (CX - 16, SY - h * 0.45, -75),
        (CX + 14, SY - h * 0.35, 65),
        (CX - 7, SY - h * 0.55, -50),
    ]
    dk = shade(sp.leaf_color, 0.78)
    for x, y, a in nodes:
        out.append(leaf(sp.leaf_shape, sp.leaf_color if x <= CX else dk, x, y, a, 1.15))
    if sp.habit == "twinning":  # tendrils / coiling tip
        out.append(
            f'<path d="M{CX - 4} {N(top)}q7 -4 3 -9q-3 -4 -8 -1M{CX + 10} '
            f'{N(SY - h * 0.55)}q8 -1 6 -8" stroke="{STEM}" fill="none" stroke-width="1.2"/>'
        )
    if stage == "flor":
        anchors = [(CX + 10, SY - h * 0.42), (CX - 12, SY - h * 0.6), (CX + 2, top + 8)]
        out.append(
            f'<g class="{cls}">'
            + "".join(flower(sp.flower_shape, sp.flower_color, x, y, 1.0) for x, y in anchors)
            + "</g>"
        )
    elif stage == "fruto":
        if sp.fruit_shape == "pod":  # bean pods hanging in a cluster
            pts = [(CX + 10, SY - h * 0.44), (CX - 12, SY - h * 0.6), (CX + 3, SY - h * 0.3)]
            out.append("".join(fruit("pod", sp.fruit_color, x, y, 1.25, 160) for x, y in pts))
        else:
            out.append(fruit(sp.fruit_shape, sp.fruit_color, CX - 10, SY - h * 0.5, 1.1))
    return "".join(out)


def grass(sp, stage, sc, cls, tip=""):
    h = 82 * sp.height_ratio * sc
    rng = _rng(sp, stage)
    out = [  # dense crown the blades arch out of, sitting on the soil line
        f'<ellipse cx="{CX}" cy="{SY - 5}" rx="9" ry="5" fill="{sp.leaf_color}"/>'
    ]
    for i in range(13):
        a = (i - 6) * 9.5 + rng(-4, 4)
        s = (h / 17) * rng(0.5, 0.75)
        out.append(_t(tip, i, leaf("linear", sp.leaf_color, CX, SY - 6, a, s)))
    for dx in (-8, 0, 9):  # flowering culms
        out.append(_stem(CX, SY, CX + dx, SY - h, 1.4))
    anchors = [(CX - 8, SY - h), (CX, SY - h - 4), (CX + 9, SY - h)]
    out.append(_blooms(sp, stage, anchors, s=1.1, cls=cls))
    return "".join(out)


def _agapanthus(sp, stage, sc, cls, tip, rng):
    """Agapanto: arching strap fountain, a tall bare scape, a ball umbel."""
    lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.8)
    out = []
    n = 7 if stage == "crecimiento" else 10
    for i in range(n):
        u = (i - (n - 1) / 2) / ((n - 1) / 2) + rng(-0.06, 0.06)  # -1 .. 1
        ln = (56 - 14 * abs(u)) * (0.55 + 0.45 * sc)
        x0, y0 = CX + u * 4, SY - 4
        tx, ty = x0 + u * ln * 0.85, y0 - ln * (0.95 - 0.5 * abs(u))
        qx, qy = x0 + u * ln * 0.3, y0 - ln * (1.05 - 0.25 * abs(u))
        w = 2.6
        s = 1 if u >= 0 else -1
        d = (
            f"M{N(x0 - s * w)} {y0}Q{N(qx - s * w)} {N(qy - w)} {N(tx)} {N(ty)}"
            f"Q{N(qx + s * w * 1.6)} {N(qy + w * 3)} {N(x0 + s * w)} {y0}Z"
        )
        out.append(_t(tip, i, f'<path d="{d}" fill="{lc if u <= 0 else dk}"/>'))
    if stage == "crecimiento":
        return "".join(out)
    ux, uy, r = CX + 3, SY - 112 * sp.height_ratio, 13
    out.append(
        f'<path d="M{CX} {SY - 6}Q{CX - 2} {N((SY + uy) / 2)} {ux} {N(uy)}" stroke="{STEM}"'
        f' fill="none" stroke-width="2"/>'
    )
    spokes, lit, shd = "", "", ""
    for i in range(16):
        a = math.tau * i / 16 + 0.2
        cx_, cy_ = math.cos(a), math.sin(a) * 0.9
        spokes += f"M{ux} {N(uy)}l{N(cx_ * r * 0.8)} {N(cy_ * r * 0.8)}"
        x, y = ux + cx_ * r * 0.8, uy + cy_ * r * 0.8
        seg = f"M{N(x)} {N(y)}l{N(cx_ * 4)} {N(cy_ * 4)}" if stage == "flor" else f"M{N(x)} {N(y)}h0"
        if cx_ - cy_ < 0.3:
            lit += seg
        else:
            shd += seg
    color = sp.flower_color if stage == "flor" else sp.fruit_color
    width = 2.8 if stage == "flor" else 3.6
    out.append(
        f'<g class="{cls}" fill="none" stroke-linecap="round"><path d="{spokes}" stroke="{STEM}"'
        f' stroke-width=".7"/><path d="{lit}" stroke="{color}" stroke-width="{width}"/>'
        f'<path d="{shd}" stroke="{shade(color, 0.8)}" stroke-width="{width}"/></g>'
    )
    return "".join(out)


def bulb_strap(sp, stage, sc, cls, tip=""):
    h = 84 * sp.height_ratio * sc
    rng = _rng(sp, stage)
    out = []
    lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.8)
    if sp.root_type != "bulb":
        return _agapanthus(sp, stage, sc, cls, tip, rng)
    for i in range(6):  # onion: tight fan of upright hollow quills
        a = (i - 2.5) * 12 + rng(-3, 3)
        out.append(
            _t(tip, i, leaf("strap", lc if a <= 0 else dk, CX, SY - 2.5, a, (h / 21) * rng(0.75, 1)))
        )
    if stage in ("flor", "fruto"):
        out.append(_stem(CX, SY, CX, SY - h * 1.2, 1.8))
        out.append(_blooms(sp, stage, [(CX, SY - h * 1.2)], s=1.3, cls=cls))
    if stage == "fruto" and sp.fruit_shape == "bulb-shoulder":
        # onion harvest: swollen bulb at the soil line, leaf tips folding over
        out.append(fruit("bulb-shoulder", sp.fruit_color, CX, SY, 1.6))
        out.append(
            leaf("strap", sp.leaf_color, CX - 8, SY - h * 0.55, -140, 0.7)
            + leaf("strap", sp.leaf_color, CX + 8, SY - h * 0.6, 140, 0.7)
        )
    return "".join(out)


def veg_leaf(sp, stage, sc, cls, tip=""):
    s = 1.4 * sc + 0.45
    # A lettuce rosette hugs the soil as a low dome of overlapping leaves:
    # the skirt is a leaf-colored mound and the outer leaves radiate over it,
    # bases nested on the dome so nothing tips below the soil line.
    out = [
        f'<ellipse cx="{CX}" cy="{N(SY - 7)}" rx="{N(20 * sc + 5)}" ry="{N(6.5 * sc + 1.5)}" '
        f'fill="{sp.leaf_color}" fill-opacity=".92"/>'
    ]
    out += [  # outer leaves: the tips ripple; the head's base stays still
        _t(
            tip,
            i,
            leaf(
                sp.leaf_shape,
                sp.leaf_color,
                CX + math.sin(math.radians(a)) * 12,
                SY - 7 - 3.5 * math.cos(math.radians(a)),
                a,
                s,
            ),
        )
        for i, a in enumerate((-55, -33, -11, 11, 33, 55))
    ]
    out += [  # inner leaves: the head fills in
        leaf(sp.leaf_shape, sp.leaf_color, CX + dx, SY - 10, a, s * 0.7)
        for dx, a in ((-6, -35), (0, -8), (5, 22), (-1, -55))
    ]
    if stage == "flor":  # bolting: a tall stalk with a small tassel
        out.append(_stem(CX, SY - 4, CX + 2, SY - 64 * sc, 1.8))
        out.append(_blooms(sp, stage, [(CX + 2, SY - 64 * sc)], s=0.85, cls=cls))
    elif stage == "fruto":  # harvest: a full dense head, not bolted
        out.append(
            f'<ellipse cx="{CX}" cy="{SY - 20}" rx="30" ry="21" '
            f'fill="{sp.leaf_color}" fill-opacity=".85"/>'
        )
        out += [
            leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 24, a, s * 0.55)
            for a in (-75, -45, -15, 15, 45)
        ]
    return "".join(out)


def veg_bush(sp, stage, sc, cls, tip=""):
    rng = _rng(sp, stage)
    if sp.habit == "creeping":  # zapallito: low sprawl, huge lobed leaves
        out = [
            _stem(CX, SY, CX - 28, SY - 18, 2.4),
            _stem(CX, SY, CX + 30, SY - 16, 2.4),
            _stem(CX, SY, CX + 2, SY - 40, 2.4),
            _stem(CX - 14, SY - 6, CX - 30, SY - 8, 2),
        ]
        for x, y, a in [
            (CX - 28, SY - 19, -55),
            (CX - 12, SY - 30, -75),
            (CX + 30, SY - 17, 50),
            (CX + 13, SY - 32, 70),
            (CX + 2, SY - 42, -5),
            (CX - 6, SY - 10, -68),
        ]:
            out.append(leaf("lobed", sp.leaf_color, x, y, a, 1.9))
        if stage == "flor":
            pts = [(CX - 19, SY - 32), (CX + 18, SY - 30), (CX, SY - 44)]
            out.append(
                f'<g class="{cls}">'
                + "".join(flower("trumpet", sp.flower_color, x, y, 1.4) for x, y in pts)
                + "</g>"
            )
        elif stage == "fruto":  # green round squash resting on the soil line
            for x, y in ((CX - 20, SY - 8), (CX + 19, SY - 8)):
                out.append(fruit("round", sp.fruit_color, x, y, 1.7))
        return "".join(out)
    # morrón: compact upright bush, glossy leaves, blocky peppers
    h = 78 * sp.height_ratio * sc
    top = SY - h
    out = [
        _stem(CX, SY, CX, top, 2.8),
        _stem(CX, SY - h * 0.3, CX - 16, top + h * 0.2, 2.2),
        _stem(CX, SY - h * 0.35, CX + 16, top + h * 0.22, 2.2),
        _stem(CX, SY - h * 0.5, CX - 10, SY - h * 0.75, 2),
        _stem(CX, SY - h * 0.55, CX + 10, SY - h * 0.78, 2),
    ]
    for x, y, a in [
        (CX - 16, top + h * 0.2, -55),
        (CX + 16, top + h * 0.22, 55),
        (CX - 10, SY - h * 0.75, -70),
        (CX + 10, SY - h * 0.78, 70),
        (CX, top, 0),
        (CX - 6, SY - h * 0.45, -80),
        (CX + 6, SY - h * 0.35, 80),
        (CX + rng(-6, 6), SY - h * 0.15, -80 if rng() < 0.5 else 80),
    ]:
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, 0.95))
    anchors = [(CX - 14, top + h * 0.3), (CX + 14, top + h * 0.35), (CX + 3, top + h * 0.5)]
    out.append(_blooms(sp, stage, anchors, s=0.95, cls=cls))
    return "".join(out)


CAGE = "#8E989C"


def _truss(kind, sp, x, y):
    """One tomato truss hanging off the stem: buds, open stars or fruit
    ripening from green through orange to the species red."""
    if kind == "buds":
        dots = "".join(f'<circle cx="{N(x + dx)}" cy="{N(y + dy)}" r="1.5"/>' for dx, dy in ((-3, 2), (0, 4), (3, 2)))
        return f'<g fill="{shade(sp.leaf_color, 0.7)}">{dots}</g>'
    if kind == "flowers":
        return "".join(
            flower("star", sp.flower_color, x + dx, y + dy, 0.5) for dx, dy in ((-4, 2), (1, 5), (5, 1))
        )
    color = {"red": sp.fruit_color, "orange": "#E8913A", "green": "#9BC266"}[kind]
    pts = ((-5, 3), (2, 7), (5, 0), (-2, 10)) if kind == "red" else ((-4, 3), (3, 5), (4, -1))
    balls = "".join(f'<circle cx="{N(x + dx)}" cy="{N(y + dy)}" r="4.4"/>' for dx, dy in pts)
    shine = "".join(
        f'<circle cx="{N(x + dx - 1.5)}" cy="{N(y + dy - 1.5)}" r="1"/>' for dx, dy in pts
    )
    return f'<g fill="{color}">{balls}</g><g fill="#FFF6EE">{shine}</g>'


def veg_vine(sp, stage, sc, cls, tip=""):
    """Tomato: zigzag vine climbing a wire cage, compound leaves and trusses
    that arrive one by one (buds, yellow stars, then ripening fruit)."""
    h = 92 * sp.height_ratio * sc
    lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.78)

    def y(t):
        return SY - h * t

    out = [
        f'<g stroke="{CAGE}" fill="none" stroke-width="1.2"><path d="M44 {SY}L36 {SY - 96}'
        f'M76 {SY}L84 {SY - 96}"/><ellipse cx="60" cy="{SY - 30}" rx="18.5" ry="3"/>'
        f'<ellipse cx="60" cy="{SY - 62}" rx="21" ry="3.5"/>'
        f'<ellipse cx="60" cy="{SY - 94}" rx="24" ry="4"/></g>',
        f'<path d="M{CX} {SY}L{CX - 2} {N(y(0.3))} {CX + 2} {N(y(0.55))} {CX - 1} {N(y(0.8))} '
        f"{CX + 1} {N(y(1))}M{CX - 1} {N(y(0.25))} {CX - 14} {N(y(0.42))}M{CX + 1} {N(y(0.45))} "
        f"{CX + 15} {N(y(0.6))}M{CX} {N(y(0.62))} {CX - 13} {N(y(0.78))}M{CX} {N(y(0.8))} "
        f'{CX + 12} {N(y(0.92))}" stroke="{STEM}" fill="none" stroke-width="2.2"/>',
    ]
    for x, t, a in [
        (CX - 14, 0.42, -70),
        (CX + 15, 0.6, 70),
        (CX - 13, 0.78, -60),
        (CX + 12, 0.92, 55),
        (CX, 1.0, -8),
        (CX - 3, 0.2, -95),
        (CX + 3, 0.3, 95),
        (CX + 5, 0.74, 85),
        (CX - 5, 0.56, -85),
        (CX + 4, 0.45, 40),
        (CX - 3, 0.88, -30),
    ]:
        out.append(leaf("compound", lc if x <= CX else dk, x, y(t), a, 1.15))
    trusses = {
        "crecimiento": [("buds", CX - 9, y(0.4))],
        "flor": [("flowers", CX - 9, y(0.4)), ("flowers", CX + 9, y(0.56)), ("buds", CX - 8, y(0.72))],
        "fruto": [
            ("red", CX - 9, y(0.38)),
            ("orange", CX + 9, y(0.54)),
            ("green", CX - 8, y(0.7)),
            ("flowers", CX + 7, y(0.86)),
        ],
    }[stage]
    out.append(f'<g class="{cls}">' + "".join(_truss(k, sp, x, yy) for k, x, yy in trusses) + "</g>")
    return "".join(out)


def veg_root(sp, stage, sc, cls, tip=""):
    out = []
    rng = _rng(sp, stage)
    for i in range(9):
        # symmetric feathery fountain; the fan is centered on the vertical so
        # no frond (nor its pinnae, nor the tip flutter) dips below the soil
        a = (i - 4) * 16 + rng(-5, 5)
        out.append(_t(tip, i, leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 2, a, 1.45 * sc + 0.35)))
    if stage == "flor":  # white lacy umbel on a thin stalk
        out.append(_stem(CX, SY - 4, CX, SY - 58 * sc, 1.6))
        out.append(_blooms(sp, stage, [(CX, SY - 58 * sc)], s=0.95, cls=cls))
    elif stage == "fruto":  # harvest: orange shoulder showing at the soil line
        out.append(fruit(sp.fruit_shape, sp.fruit_color, CX, SY, 1.5))
    return "".join(out)


def aromatic(sp, stage, sc, cls, tip=""):
    rng = _rng(sp, stage)
    if sp.habit == "cushion":  # lavender: grey needle dome + a fan of beaded spikes
        lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.8)
        rx, ry = 11 + 7 * sc, 5 + 4 * sc
        out = [mass(lc, [(CX, SY - ry, rx, ry)])]
        lit, shd = "", ""
        for i in range(15):  # needles bristling off the dome
            a = math.radians((i - 7) * 12 + rng(-3, 3))
            x0, y0 = CX + math.sin(a) * rx * 0.75, SY - ry - math.cos(a) * ry * 0.7
            seg = f"M{N(x0)} {N(y0)}l{N(math.sin(a) * 8)} {N(-math.cos(a) * 9)}"
            if x0 <= CX:
                lit += seg
            else:
                shd += seg
        out.append(
            f'<path d="{lit}" stroke="{lc}" fill="none" stroke-width="1.5"/>'
            f'<path d="{shd}" stroke="{dk}" fill="none" stroke-width="1.5"/>'
        )
        stems, heads = "", ""
        n = 5 if stage == "crecimiento" else 9
        for i in range(n):
            u = (i - (n - 1) / 2) / ((n - 1) / 2)  # -1 .. 1 across the fan
            tx = CX + u * 30
            ty = SY - (104 - 26 * u * u) * sc * sp.height_ratio
            stems += f"M{N(CX + u * 6)} {N(SY - ry)}Q{N(CX + u * 12)} {N((SY + ty) / 2)} {N(tx)} {N(ty)}"
            heads += f"M{N(tx)} {N(ty)}l{N(-u * 2)} 15"
        out.append(f'<path d="{stems}" stroke="{dk}" fill="none" stroke-width="1.1"/>')
        if stage in ("flor", "fruto"):
            color = sp.flower_color if stage == "flor" else sp.fruit_color
            out.append(
                f'<path class="{cls}" d="{heads}" stroke="{color}" fill="none" stroke-width="3.6"'
                f' stroke-linecap="round" stroke-dasharray="2.4 1.1"/>'
            )
        return "".join(out)
    if sp.habit == "creeping":  # mint: runners along the soil, lilac tips
        h = 62 * sp.height_ratio * sc + 16
        out = [
            f'<path d="M{CX - 30} {SY - 2}Q{CX} {SY - 7} {CX + 30} {SY - 2}" '
            f'stroke="{STEM}" fill="none" stroke-width="1.8"/>'
        ]
        for dx, up in ((-27, 0.75), (-9, 1.0), (9, 0.9), (27, 0.7)):
            out.append(_stem(CX + dx, SY - 3, CX + dx * 1.05, SY - h * up, 2.2))
            out.append(
                leaf(sp.leaf_shape, sp.leaf_color, CX + dx * 1.05, SY - h * up * 0.7, -65, 0.7)
            )
            out.append(
                leaf(sp.leaf_shape, sp.leaf_color, CX + dx * 1.05, SY - h * up * 0.7, 65, 0.7)
            )
            out.append(
                leaf(sp.leaf_shape, sp.leaf_color, CX + dx * 1.05, SY - h * up * 0.4, -70, 0.55)
            )
        anchors = [
            (CX + dx * 1.05, SY - h * up)
            for dx, up in ((-27, 0.75), (-9, 1.0), (9, 0.9), (27, 0.7))
        ]
        out.append(_blooms(sp, stage, anchors, s=0.75, cls=cls))
        return "".join(out)
    if sp.leaf_shape == "feathery":  # fennel: tall wiry stems + flat umbels
        h = 84 * sp.height_ratio * sc
        out = [
            _t(tip, i, leaf("feathery", sp.leaf_color, CX, SY - 2, a, 1.0))
            for i, a in enumerate((-68, -44, -20, 8, 34))
        ]
        tops = []
        for dx in (-8, 5):
            bend = dx * 0.6
            tip_ = (CX + dx + bend, SY - h + abs(dx))
            out.append(
                f'<path d="M{CX} {SY}Q{CX + dx} {N(SY - h * 0.55)} {N(tip_[0])} '
                f'{N(tip_[1])}" stroke="{STEM}" fill="none" stroke-width="2"/>'
            )
            tops.append(tip_)
            for t in (0.4, 0.65):
                out.append(
                    leaf(
                        "feathery",
                        sp.leaf_color,
                        CX + dx * t,
                        SY - h * t + abs(dx) * t * 0.4,
                        -60 if dx < 0 else 60,
                        0.7,
                    )
                )
        out.append(_blooms(sp, stage, tops, s=1.15, cls=cls))
        if stage == "fruto":  # harvest: the swollen pale bulb at the soil line
            out.append(fruit("bulb-shoulder", sp.root_color, CX, SY, 2.4))
            out.append(
                f'<path d="M{N(CX - 11)} {SY - 2}q-1 -7 2 -11M{CX} {SY - 2}v-12'
                f'M{N(CX + 11)} {SY - 2}q1 -7 -2 -11" stroke="#B3A985" fill="none"'
                f' stroke-width="1.1"/>' + f'<path d="M{N(CX - 6)} {SY - 13}v-7M{CX} {SY - 14}v-8'
                f'M{N(CX + 6)} {SY - 13}v-7" stroke="{STEM}" fill="none"'
                f' stroke-width="1.8"/>'
            )
        return "".join(out)
    # basil: a rounded bush of big glossy cupped leaves in opposite pairs,
    # pinched tops; white whorled spikes with green bracts at flor
    h = 88 * sp.height_ratio * sc + 16
    lc, dk = sp.leaf_color, shade(sp.leaf_color, 0.78)
    out = []
    stems = ""
    tops = []
    for dx in (-14, -5, 5, 14):
        tx, ty = CX + dx * 1.3, SY - h + abs(dx) * 0.9
        stems += f"M{CX + dx * 0.15:.1f} {SY}Q{CX + dx * 0.4:.1f} {N(SY - h * 0.5)} {N(tx)} {N(ty)}"
        tops.append((tx, ty))
        for k in range(3):
            t = 0.38 + k * 0.22
            x = CX + dx * 0.15 + (tx - CX - dx * 0.15) * t * t
            yy = SY + (ty - SY) * t
            s = 1.25 - 0.18 * k
            out.append(leaf(sp.leaf_shape, lc, x, yy, -62 - k * 8, s))
            out.append(leaf(sp.leaf_shape, dk, x, yy, 62 + k * 8, s))
        out.append(leaf(sp.leaf_shape, lc if dx < 0 else dk, tx, ty, dx * 2, 0.8))
    out.append(leaf(sp.leaf_shape, lc, CX, SY - h * 0.55, 0, 1.2))
    out.insert(0, f'<path d="{stems}" stroke="{STEM}" fill="none" stroke-width="2"/>')
    if stage in ("flor", "fruto"):
        color = sp.flower_color if stage == "flor" else sp.fruit_color
        spikes = "".join(f"M{N(x)} {N(y - 2)}v-14" for x, y in tops)
        out.append(
            f'<g class="{cls}" fill="none" stroke-linecap="round"><path d="{spikes}" stroke="{dk}"'
            f' stroke-width="4"/><path d="{spikes}" stroke="{color}" stroke-width="2.8"'
            f' stroke-dasharray="1.4 2.2"/></g>'
        )
    return "".join(out)


def tall_crop(sp, stage, sc, cls, tip=""):
    h = 88 * sp.height_ratio * sc
    top = SY - h
    out = [_stem(CX, SY, CX, top, 3.6)]
    for t, side in [(0.16, -1), (0.3, 1), (0.44, -1), (0.58, 1), (0.72, -1), (0.84, 1)]:
        y = SY - h * t
        a = side * (52 + (1 - t) * 12)  # leaves arch up and out, lower ones wider
        out.append(leaf(sp.leaf_shape, sp.leaf_color, CX, y, a, 1.35))
    if stage in ("flor", "fruto"):
        out.append(f'<g class="{cls}">{flower(sp.flower_shape, sp.flower_color, CX, top, 1.2)}</g>')
    if stage == "fruto":  # two husked ears with silk
        out.append(fruit(sp.fruit_shape, sp.fruit_color, CX + 5, SY - h * 0.5, 1.3))
        out.append(fruit(sp.fruit_shape, sp.fruit_color, CX - 5, SY - h * 0.34, 1.15))
    return "".join(out)


DRAW = {
    "tree": tree,
    "shrub": shrub,
    "perennial": perennial,
    "climber": climber,
    "grass": grass,
    "bulb-strap": bulb_strap,
    "veg-leaf": veg_leaf,
    "veg-bush": veg_bush,
    "veg-vine": veg_vine,
    "veg-root": veg_root,
    "aromatic": aromatic,
    "tall-crop": tall_crop,
}

STAGE_SCALE = {"crecimiento": 0.72, "flor": 1.0, "fruto": 1.0}


def draw(sp, stage: str, cls: str, tip: str = "") -> str:
    if stage == "brote":
        return sprout(sp)
    return DRAW[sp.archetype](sp, stage, STAGE_SCALE[stage], cls, tip)
