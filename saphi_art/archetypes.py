"""Archetype skeletons: how a plant's body is built per growth stage.

Canvas conventions: viewBox 0 0 120 150, soil line at SY, plant centered
on CX. ``sc`` is the growth-stage scale (crecimiento < adult). Flowers
appear at ``flor``; fruits/seed heads at ``fruto`` (for edibles that is
the harvest, for ornamentals the mature/seed form).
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


def sprout(sp):
    """Generic seedling: two cotyledons plus a hint of the true leaf."""
    return (
        f'<path d="M{CX} {SY}V{SY - 14}" stroke="{STEM}" fill="none" stroke-width="2"/>'
        + leaf("round", sp.leaf_color, CX, SY - 12, -58, 0.55)
        + leaf("round", sp.leaf_color, CX, SY - 12, 58, 0.55)
        + leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 14, 0, 0.45)
    )


def _stem(x1, y1, x2, y2, w=2.4, color=STEM):
    return (
        f'<path d="M{N(x1)} {N(y1)} {N(x2)} {N(y2)}" '
        f'stroke="{color}" fill="none" stroke-width="{w}"/>'
    )


def _blooms(sp, stage, points, s=1.0):
    """Flowers at flor, fruit/dry markers at fruto, on the given anchors."""
    if stage == "flor":
        return "".join(flower(sp.flower_shape, sp.flower_color, x, y, s) for x, y in points)
    if stage == "fruto":
        return "".join(fruit(sp.fruit_shape, sp.fruit_color, x, y, s) for x, y in points)
    return ""


def tree(sp, stage, sc, cls):
    h = 95 * sp.height_ratio * sc
    top = SY - h
    tw = 5.5 * min(1.0, sc + 0.2)
    canopy_r = 30 * sp.height_ratio**0.5 * min(1.0, sc + 0.25)
    cy = top + canopy_r * 0.15
    out = [
        _stem(CX, SY, CX, top + canopy_r * 0.5, tw, WOOD),
        _stem(CX, top + canopy_r * 0.55, CX - canopy_r * 0.55, top + canopy_r * 0.2, 2.2, WOOD),
        _stem(CX, top + canopy_r * 0.55, CX + canopy_r * 0.55, top + canopy_r * 0.2, 2.2, WOOD),
        f'<ellipse cx="{CX}" cy="{N(cy)}" rx="{N(canopy_r)}" ry="{N(canopy_r * 0.78)}" '
        f'fill="{sp.leaf_color}" fill-opacity=".9" class="{cls}"/>',
    ]
    rng = _rng(sp, stage)
    n_leaves = 5 if sp.leaf_shape in ("pinnate", "trifoliate", "feathery") else 8
    for _ in range(n_leaves):
        a = rng(0, math.tau)
        r = canopy_r * rng(0.25, 0.8)
        x, y = CX + r * math.cos(a), cy + r * 0.72 * math.sin(a)
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, rng(-40, 40), 0.7))
    anchors = [
        (CX - canopy_r * 0.6, cy + canopy_r * 0.35),
        (CX + canopy_r * 0.55, cy + canopy_r * 0.3),
        (CX, cy - canopy_r * 0.7),
        (CX - canopy_r * 0.2, cy + canopy_r * 0.6),
    ]
    out.append(_blooms(sp, stage, anchors, s=max(0.9, sc)))
    if sp.key == "gleditsia-triacanthos":  # signature trunk thorns
        out.append(
            f'<path d="M{CX - 2} {N(SY - h * 0.3)}l-5 -3M{CX + 2} {N(SY - h * 0.45)}l5 -3" '
            f'stroke="{WOOD}" fill="none" stroke-width="1.4"/>'
        )
    return "".join(out)


def shrub(sp, stage, sc, cls):
    h = 80 * sp.height_ratio * sc
    top = SY - h
    rng = _rng(sp, stage)
    out = [
        _stem(CX, SY, CX - 9, top + h * 0.4, 2.8, WOOD),
        _stem(CX, SY, CX, top + h * 0.3, 3, WOOD),
        _stem(CX, SY, CX + 9, top + h * 0.4, 2.8, WOOD),
    ]
    blob_w, blob_h = 26 * sp.height_ratio**0.5 * (sc * 0.7 + 0.3), h * 0.62
    for i in range(11):
        a = i * math.tau / 11 + rng(-0.2, 0.2)
        x = CX + blob_w * math.cos(a) * rng(0.55, 1)
        y = top + blob_h * 0.4 + blob_h * 0.5 * math.sin(a) * rng(0.55, 1)
        out.append(
            leaf(sp.leaf_shape, sp.leaf_color, x, y, math.degrees(a) - 90 + rng(-15, 15), 0.9)
        )
    anchors = [
        (CX - blob_w * 0.7, top + blob_h * 0.35),
        (CX + blob_w * 0.7, top + blob_h * 0.4),
        (CX, top + blob_h * 0.1),
    ]
    if sp.flower_shape == "mophead":
        anchors = [(CX - 12, top + 8), (CX + 11, top + 12), (CX, top + 2)]
        out.append(_blooms(sp, stage, anchors, s=1.35))
    elif sp.flower_shape == "cup":
        for _ in range(3):
            anchors.append((CX + rng(-16, 16), top + rng(6, 22)))
        out.append(_blooms(sp, stage, anchors, s=0.9))
    elif sp.flower_shape == "star":  # rosemary: small blue stars along stems
        pts = [(CX - 9, top + h * 0.32), (CX, top + h * 0.2), (CX + 9, top + h * 0.34)]
        out.append(_blooms(sp, stage, pts, s=0.45))
    else:
        out.append(_blooms(sp, stage, anchors))
    return "".join(out)


def perennial(sp, stage, sc, cls):
    h = 72 * sp.height_ratio * sc
    top = SY - h
    rng = _rng(sp, stage)
    out = []
    if sp.habit == "rosette":  # e.g. strawberry: low leaf rosette
        for i in range(6):
            a = -90 + (i - 2.5) * 30
            out.append(leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 2, a, 0.9 + 0.15 * (i % 2)))
        anchors = [(CX - 10, SY - 10), (CX + 10, SY - 9), (CX + 1, SY - 14)]
        out.append(_blooms(sp, stage, anchors, s=0.75))
        if stage == "fruto":
            out.append(fruit("runner", sp.fruit_color, CX + 6, SY - 2, 0.8))
        return "".join(out)
    for dx in (-7, 0, 7):  # clump of herbaceous stems
        bend = dx * 0.4 + rng(-2, 2)
        out.append(_stem(CX, SY, CX + dx + bend, top + abs(dx) * 0.4, 2.2))
        for k in range(3):
            t = 0.3 + k * 0.25
            x = CX + (dx + bend) * t
            y = SY + (top + abs(dx) * 0.4 - SY) * t
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, -50 if dx <= 0 else 50, 0.7))
    anchors = [(CX + dx + dx * 0.4, top + abs(dx) * 0.4) for dx in (-7, 0, 7)]
    out.append(_blooms(sp, stage, anchors, s=0.9))
    return "".join(out)


def climber(sp, stage, sc, cls):
    h = 100 * sp.height_ratio * sc
    top = SY - h
    out = [
        f'<path d="M{CX} {SY}C{CX - 22} {N(SY - h * 0.3)} {CX + 18} {N(SY - h * 0.55)} '
        f'{CX - 6} {N(SY - h * 0.8)}Q{CX - 16} {N(top + 6)} {CX - 4} {N(top)}" '
        f'stroke="{STEM}" fill="none" stroke-width="2.2"/>'
    ]
    nodes = [
        (CX - 12, SY - h * 0.32, -60),
        (CX + 10, SY - h * 0.52, 55),
        (CX - 8, SY - h * 0.75, -65),
        (CX - 4, top + 4, -30),
    ]
    for x, y, a in nodes:
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, 0.9))
    if sp.habit == "twinning":  # tendrils / coiling tip
        out.append(
            f'<path d="M{CX - 4} {N(top)}q6 -4 3 -8M{CX + 8} {N(SY - h * 0.55)}q7 -1 6 -7" '
            f'stroke="{STEM}" fill="none" stroke-width="1.2"/>'
        )
    anchors = [(CX + 8, SY - h * 0.44), (CX - 10, SY - h * 0.62)]
    out.append(_blooms(sp, stage, anchors, s=0.85))
    return "".join(out)


def grass(sp, stage, sc, cls):
    h = 80 * sp.height_ratio * sc
    rng = _rng(sp, stage)
    out = []
    for i in range(9):
        a = -90 + (i - 4) * 18 + rng(-4, 4)
        s = (h / 17) * rng(0.5, 0.75)
        out.append(leaf("linear", sp.leaf_color, CX, SY, a, s))
    for dx in (-6, 2, 8):  # flowering culms
        out.append(_stem(CX, SY, CX + dx, SY - h, 1.4))
    anchors = [(CX - 6, SY - h), (CX + 2, SY - h - 4), (CX + 8, SY - h)]
    out.append(_blooms(sp, stage, anchors, s=0.9))
    return "".join(out)


def bulb_strap(sp, stage, sc, cls):
    h = 70 * sp.height_ratio * sc
    rng = _rng(sp, stage)
    out = []
    for i in range(7):
        a = -90 + (i - 3) * 22 + rng(-5, 5)
        out.append(leaf(sp.leaf_shape, sp.leaf_color, CX, SY, a, (h / 23) * rng(0.7, 1)))
    if stage in ("flor", "fruto"):
        out.append(_stem(CX, SY, CX, SY - h * 1.15, 1.8))
        out.append(_blooms(sp, stage, [(CX, SY - h * 1.15)], s=1.1))
    if stage == "fruto":
        out.append(fruit("bulb-shoulder", sp.fruit_color, CX, SY, 1.0))
    return "".join(out)


def veg_leaf(sp, stage, sc, cls):
    s = 1.0 * sc + 0.4
    out = [
        leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 1, a, s)
        for a in (-90, -60, -120, -30, -150, 0, 180)
    ]
    if stage in ("flor", "fruto"):  # bolting
        out.append(_stem(CX, SY, CX, SY - 44 * sc, 1.8))
        out.append(_blooms(sp, stage, [(CX, SY - 44 * sc)], s=0.8))
    return "".join(out)


def veg_bush(sp, stage, sc, cls):
    h = 65 * sp.height_ratio * sc
    top = SY - h
    rng = _rng(sp, stage)
    spread = 14 + 10 * (sp.habit == "creeping")
    out = [
        _stem(CX, SY, CX, top, 2.6),
        _stem(CX, SY - h * 0.3, CX - spread, top + h * 0.15, 2),
        _stem(CX, SY - h * 0.35, CX + spread, top + h * 0.2, 2),
    ]
    for x, y, a in [
        (CX - spread, top + h * 0.15, -55),
        (CX + spread, top + h * 0.2, 55),
        (CX - spread * 0.5, SY - h * 0.5, -70),
        (CX + spread * 0.5, SY - h * 0.55, 70),
        (CX, top, 0),
        (CX + rng(-6, 6), SY - h * 0.15, -80 if rng() < 0.5 else 80),
    ]:
        out.append(
            leaf(
                sp.leaf_shape,
                sp.leaf_color,
                x,
                y,
                a,
                1.15 if sp.leaf_shape == "lobed" else 0.8,
            )
        )
    anchors = [
        (CX - spread * 0.8, top + h * 0.3),
        (CX + spread * 0.8, top + h * 0.35),
        (CX + 3, top + h * 0.5),
    ]
    out.append(_blooms(sp, stage, anchors, s=1.0))
    return "".join(out)


def veg_vine(sp, stage, sc, cls):
    h = 80 * sp.height_ratio * sc
    top = SY - h
    out = [
        _stem(CX, SY, CX, top, 2.6),
        _stem(CX, SY - h * 0.25, CX - 16, SY - h * 0.55, 2),
        _stem(CX, SY - h * 0.45, CX + 16, SY - h * 0.75, 2),
    ]
    for x, y, a in [
        (CX - 16, SY - h * 0.55, -60),
        (CX - 8, SY - h * 0.38, -75),
        (CX + 16, SY - h * 0.75, 60),
        (CX + 8, SY - h * 0.6, 75),
        (CX, SY - h * 0.85, -25),
        (CX + 6, SY - h * 0.1, 70),
    ]:
        out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, 0.85))
    anchors = [(CX - 14, SY - h * 0.6), (CX + 14, SY - h * 0.8)]
    if stage == "fruto":  # tomato cluster
        anchors = [(CX - 13, SY - h * 0.58), (CX + 13, SY - h * 0.78), (CX + 6, SY - h * 0.4)]
    out.append(_blooms(sp, stage, anchors, s=0.8))
    return "".join(out)


def veg_root(sp, stage, sc, cls):
    out = []
    rng = _rng(sp, stage)
    for i in range(7):
        a = -90 + (i - 3) * 24 + rng(-6, 6)
        out.append(leaf(sp.leaf_shape, sp.leaf_color, CX, SY - 1, a, 1.1 * sc + 0.3))
    if stage in ("flor", "fruto"):
        out.append(_stem(CX, SY - 4, CX, SY - 46 * sc, 1.6))
        out.append(_blooms(sp, stage, [(CX, SY - 46 * sc)], s=0.8))
    if stage == "fruto":
        out.append(fruit(sp.fruit_shape, sp.fruit_color, CX, SY, 1.1))
    return "".join(out)


def aromatic(sp, stage, sc, cls):
    rng = _rng(sp, stage)
    if sp.habit == "cushion":  # lavender: needle mound + long spikes
        out = [
            leaf(
                sp.leaf_shape,
                sp.leaf_color,
                CX,
                SY,
                -90 + (i - 4) * 20 + rng(-5, 5),
                1.15,
            )
            for i in range(9)
        ]
        for dx in (-8, 0, 8):
            out.append(_stem(CX, SY - 6, CX + dx, SY - 34 * sc, 1.4))
        anchors = [(CX + dx, SY - 34 * sc) for dx in (-8, 0, 8)]
        out.append(_blooms(sp, stage, anchors, s=0.8))
        return "".join(out)
    h = 60 * sp.height_ratio * sc
    out = []
    if sp.habit == "creeping":  # mint: low spreading square stems
        for dx, dxx in ((-16, -22), (0, 0), (16, 22)):
            out.append(_stem(CX, SY, CX + dxx, SY - h * 0.55 + abs(dx) * 0.2, 2))
        leaves_xy = [
            (CX - 22, SY - h * 0.5, -70),
            (CX - 10, SY - h * 0.3, -75),
            (CX, SY - h * 0.55, 0),
            (CX + 10, SY - h * 0.3, 75),
            (CX + 22, SY - h * 0.5, 70),
            (CX + 5, SY - h * 0.15, 80),
        ]
        for x, y, a in leaves_xy:
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, a, 0.75))
        anchors = [(CX - 22, SY - h * 0.55), (CX, SY - h * 0.6), (CX + 22, SY - h * 0.55)]
        out.append(_blooms(sp, stage, anchors, s=0.7))
        return "".join(out)
    # upright aromatic (basil, fennel): paired leaves along stems
    for dx in (-6, 4):
        bend = dx * 0.5
        out.append(_stem(CX, SY, CX + dx + bend, SY - h, 2.2))
        for k in range(3):
            t = 0.35 + k * 0.2
            x = CX + (dx + bend) * t
            y = SY - h * t
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, -55, 0.7))
            out.append(leaf(sp.leaf_shape, sp.leaf_color, x, y, 55, 0.7))
    anchors = [(CX - 6 - 3, SY - h), (CX + 4 + 2, SY - h)]
    out.append(_blooms(sp, stage, anchors, s=0.8))
    return "".join(out)


def tall_crop(sp, stage, sc, cls):
    h = 85 * sp.height_ratio * sc
    top = SY - h
    out = [_stem(CX, SY, CX, top, 3.4)]
    for t, side in [(0.15, -1), (0.35, 1), (0.55, -1), (0.75, 1)]:
        y = SY - h * t
        a = -90 + side * 55
        out.append(leaf(sp.leaf_shape, sp.leaf_color, CX, y, a, 1.15))
    if stage in ("flor", "fruto"):
        out.append(flower(sp.flower_shape, sp.flower_color, CX, top, 1.0))
    if stage == "fruto":
        out.append(fruit(sp.fruit_shape, sp.fruit_color, CX + 4, SY - h * 0.45, 1.1))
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

STAGE_SCALE = {"brote": 0.2, "crecimiento": 0.58, "flor": 1.0, "fruto": 1.0}


def draw(sp, stage: str, cls: str) -> str:
    if stage == "brote":
        return sprout(sp)
    return DRAW[sp.archetype](sp, stage, STAGE_SCALE[stage], cls)
