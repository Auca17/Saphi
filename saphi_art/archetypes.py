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

from saphi_art.parts import N, flower, fruit, leaf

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


def _tree_spread(sp, stage, sc, cls, rng):
    """Ceibo: irregular spreading crown, twisted trunk, red pea clusters."""
    h = 96 * sp.height_ratio * sc
    top = SY - h
    out = [
        f'<path d="M{CX} {SY}C{CX - 7} {N(SY - h * 0.35)} {CX + 6} {N(SY - h * 0.6)} '
        f'{CX - 3} {N(SY - h * 0.75)}" stroke="{WOOD}" fill="none" stroke-width="5"/>',
        _stem(CX - 2, SY - h * 0.55, CX - 22, SY - h * 0.85, 2.6, WOOD),
        _stem(CX, SY - h * 0.62, CX + 24, SY - h * 0.88, 2.4, WOOD),
    ]
    crown_y = top + 14
    for dx, dy, rx, ry in ((-31, 13, 19, 8), (0, -2, 26, 11), (31, 11, 19, 8)):
        out.append(
            f'<ellipse cx="{N(CX + dx)}" cy="{N(crown_y + dy)}" rx="{N(rx * min(1, sc + 0.2))}" '
            f'ry="{N(ry * min(1, sc + 0.2))}" fill="{sp.leaf_color}" fill-opacity=".92" '
            f'class="{cls}"/>'
        )
    for _ in range(5):
        x = CX + rng(-32, 32)
        y = crown_y + rng(-10, 14)
        out.append(leaf("trifoliate", sp.leaf_color, x, y, rng(-50, 50), 0.8))
    anchors = [
        (CX - 42, crown_y + 8),
        (CX - 18, crown_y - 10),
        (CX + 4, crown_y - 14),
        (CX + 28, crown_y - 4),
        (CX + 42, crown_y + 9),
        (CX + 12, crown_y + 10),
    ]
    if stage == "flor":
        out.append(
            f'<g class="{cls}">'
            + "".join(flower("pea", sp.flower_color, x, y, 1.0) for x, y in anchors)
            + "</g>"
        )
    elif stage == "fruto":
        out.append("".join(fruit("pod", sp.fruit_color, x, y, 0.9, 150) for x, y in anchors[:4]))
    return "".join(out)


def _tree_airy(sp, stage, sc, cls, rng):
    """Gleditsia: tall trunk with thorns, lacy pinnate crown, hanging pods."""
    h = 108 * sp.height_ratio * sc
    top = SY - h
    tw = 5 * min(1.0, sc + 0.2)
    out = [_stem(CX, SY, CX, top + 30, tw, WOOD)]
    out.append(_stem(CX, top + 52, CX - 18, top + 30, 2, WOOD))
    out.append(_stem(CX, top + 58, CX + 20, top + 34, 2, WOOD))
    cy = top + 26
    cloud = []
    for _ in range(11):  # sparse fine pinnate cloud, no solid crown
        a = rng(0, math.tau)
        r = rng(0.3, 1.0)
        x = CX + 40 * r * math.cos(a)
        y = cy + 24 * r * math.sin(a)
        cloud.append(
            leaf("pinnate", sp.leaf_color, x, y, rng(-60, 60), rng(0.5, 0.75) + 0.35 * (sc - 1))
        )
    out.append(f'<g class="{cls}">{"".join(cloud)}</g>')  # lacy canopy trails the trunk
    if stage == "fruto":  # long dark pods hanging under the crown
        for x, y in ((CX - 26, cy + 22), (CX - 4, cy + 30), (CX + 22, cy + 24)):
            out.append(fruit("pod", sp.fruit_color, x, y, 1.7, 165))
    out.append(  # signature trunk thorns
        f'<path d="M{CX - 2} {N(SY - h * 0.28)}l-6 -3M{CX + 2} {N(SY - h * 0.42)}l6 -3'
        f'M{CX - 2} {N(SY - h * 0.55)}l-5 -4" stroke="{WOOD}" fill="none" stroke-width="1.5"/>'
    )
    return "".join(out)


def _tree_round(sp, stage, sc, cls, rng):
    """Robinia: dense round crown, hanging white racemes, flat brown pods."""
    h = 96 * sp.height_ratio * sc
    top = SY - h
    tw = 5.5 * min(1.0, sc + 0.2)
    canopy_r = 27 * min(1.0, sc + 0.25)
    cy = top + canopy_r + 2
    out = [
        _stem(CX, SY, CX, cy + canopy_r * 0.4, tw, WOOD),
        _stem(CX, cy + canopy_r * 0.2, CX - canopy_r * 0.6, cy - canopy_r * 0.3, 2.2, WOOD),
        _stem(CX, cy + canopy_r * 0.2, CX + canopy_r * 0.6, cy - canopy_r * 0.3, 2.2, WOOD),
        f'<ellipse cx="{CX}" cy="{N(cy)}" rx="{N(canopy_r)}" ry="{N(canopy_r * 0.9)}" '
        f'fill="{sp.leaf_color}" fill-opacity=".92" class="{cls}"/>',
    ]
    for _ in range(6):
        a = rng(0, math.tau)
        r = canopy_r * rng(0.3, 0.85)
        out.append(
            leaf(
                "pinnate",
                sp.leaf_color,
                CX + r * math.cos(a),
                cy + r * 0.8 * math.sin(a),
                rng(-40, 40),
                0.65,
            )
        )
    anchors = [
        (CX - canopy_r * 0.62, cy + canopy_r * 0.72),
        (CX + 1, cy + canopy_r * 0.85),
        (CX + canopy_r * 0.6, cy + canopy_r * 0.68),
    ]
    if stage == "flor":  # white racemes hang below the crown
        out.append(
            f'<g class="{cls}">'
            + "".join(flower("raceme", sp.flower_color, x, y, 1.15) for x, y in anchors)
            + "</g>"
        )
    elif stage == "fruto":  # flat brown pods hang below the crown
        out.append("".join(fruit("pod", sp.fruit_color, x, y - 2, 1.15, 168) for x, y in anchors))
    return "".join(out)


def tree(sp, stage, sc, cls, tip=""):
    rng = _rng(sp, stage)
    if sp.crown == "spread":
        return _tree_spread(sp, stage, sc, cls, rng)
    if sp.crown == "airy":
        return _tree_airy(sp, stage, sc, cls, rng)
    return _tree_round(sp, stage, sc, cls, rng)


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


def climber(sp, stage, sc, cls, tip=""):
    h = 92 * sp.height_ratio * sc
    top = SY - h
    out = [
        f'<path d="M{CX} {SY}C{CX - 24} {N(SY - h * 0.3)} {CX + 20} {N(SY - h * 0.55)} '
        f'{CX - 6} {N(SY - h * 0.8)}Q{CX - 16} {N(top + 6)} {CX - 4} {N(top)}" '
        f'stroke="{STEM}" fill="none" stroke-width="2.4"/>'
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
    ls = 1.0 if sp.leaf_shape == "lobed" else 0.9
    for x, y, a in nodes:
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, ls))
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


def bulb_strap(sp, stage, sc, cls, tip=""):
    h = 84 * sp.height_ratio * sc
    rng = _rng(sp, stage)
    out = []
    if sp.root_type == "bulb":  # onion: tight fan of upright hollow quills
        for i in range(6):
            a = (i - 2.5) * 12 + rng(-3, 3)
            out.append(
                _t(tip, i, leaf("strap", sp.leaf_color, CX, SY - 2.5, a, (h / 21) * rng(0.75, 1)))
            )
    else:  # agapanthus: wide fan of arching flat straps over a dense clump
        out.append(f'<ellipse cx="{CX}" cy="{SY - 5}" rx="11" ry="5" fill="{sp.leaf_color}"/>')
        for i in range(9):
            a = (i - 4) * 14 + rng(-5, 5)
            out.append(
                _t(tip, i, leaf("strap", sp.leaf_color, CX, SY - 7, a, (h / 22) * rng(0.7, 1)))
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


def veg_vine(sp, stage, sc, cls, tip=""):
    """Tomato: bushy vine tied to a stake, serrated leaves, fruit trusses."""
    h = 92 * sp.height_ratio * sc
    top = SY - h
    out = [
        _stem(CX + 16, SY, CX + 16, top - 6, 2.2, WOOD),  # the stake
        _stem(CX, SY, CX + 2, top, 2.6),
        _stem(CX, SY - h * 0.25, CX - 18, SY - h * 0.55, 2),
        _stem(CX + 1, SY - h * 0.45, CX + 17, SY - h * 0.72, 2),
        _stem(CX + 1, SY - h * 0.62, CX - 12, SY - h * 0.85, 2),
    ]
    for x, y, a in [
        (CX - 18, SY - h * 0.55, -60),
        (CX - 9, SY - h * 0.38, -75),
        (CX + 17, SY - h * 0.72, 60),
        (CX + 8, SY - h * 0.58, 75),
        (CX + 2, SY - h * 0.88, -25),
        (CX + 6, SY - h * 0.12, 70),
        (CX - 12, SY - h * 0.85, -70),
        (CX - 2, SY - h * 0.7, 30),
    ]:
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, 0.85))
    if stage == "flor":
        anchors = [(CX - 15, SY - h * 0.6), (CX + 14, SY - h * 0.78), (CX + 4, SY - h * 0.45)]
        out.append(
            f'<g class="{cls}">'
            + "".join(flower(sp.flower_shape, sp.flower_color, x, y, 0.9) for x, y in anchors)
            + "</g>"
        )
    elif stage == "fruto":  # trusses of round red tomatoes
        for x, y, s in [
            (CX - 14, SY - h * 0.58, 0.95),
            (CX - 10, SY - h * 0.5, 0.8),
            (CX + 13, SY - h * 0.76, 0.95),
            (CX + 5, SY - h * 0.42, 0.85),
        ]:
            out.append(fruit("round", sp.fruit_color, x, y, s))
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
    if sp.habit == "cushion":  # lavender: needle mound + many bare purple spikes
        out = [f'<ellipse cx="{CX}" cy="{SY - 7}" rx="15" ry="6.5" fill="{sp.leaf_color}"/>']
        for i in range(13):
            a = (i - 6) * 11 + rng(-4, 4)
            out.append(
                leaf(
                    sp.leaf_shape,
                    sp.leaf_color,
                    CX + math.sin(math.radians(a)) * 11,
                    SY - 6 - 4.5 * math.cos(math.radians(a)),
                    a,
                    1.7,
                )
            )
        tops = []
        for dx, h in ((-22, 80), (-11, 92), (0, 104), (11, 92), (22, 80)):
            tip_y = SY - h * sc * sp.height_ratio
            out.append(_stem(CX, SY - 8, CX + dx, tip_y + 8, 1.4))
            tops.append((CX + dx, tip_y + 8))
        heads = ""
        if stage == "flor":
            heads = "".join(flower("spike", sp.flower_color, x, y, 1.1) for x, y in tops)
        elif stage == "fruto":
            heads = "".join(fruit("dry-spike", sp.fruit_color, x, y, 1.0) for x, y in tops)
        if heads:
            out.append(f'<g class="{cls}">{heads}</g>')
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
    # basil: upright bushy stems with big glossy opposite leaves
    h = 88 * sp.height_ratio * sc + 16
    out = []
    for dx in (-8, 2, 9):
        bend = dx * 0.5
        out.append(_stem(CX, SY, CX + dx + bend, SY - h + abs(dx), 2.2))
        for k in range(3):
            t = 0.3 + k * 0.2
            x = CX + (dx + bend) * t
            y = SY - h * t + abs(dx) * t * 0.3
            s = 1.0 - 0.12 * k
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, -58, s))
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, 58, s))
    anchors = [(CX + dx + dx * 0.5, SY - h + abs(dx)) for dx in (-8, 2, 9)]
    out.append(_blooms(sp, stage, anchors, s=0.9, cls=cls))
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
