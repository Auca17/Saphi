"""Bodies for the Argentine extension (demo-v3): Cuyo/NOA natives and the
edibles people grow there.

Same canvas and stage grammar as ``archetypes`` (viewBox 120x150, soil at
SY, brote/crecimiento/flor/fruto). Each species gets its own drawer keyed
by species key, because the point of the catalog is that no two plants
read alike: a jarilla is a vase of dark stems, a retamo a green broom, a
zampa a silver mound. ``archetypes.draw`` consults ``DRAW_KEY`` first,
``sprout`` consults ``SPROUTS`` for the new seedling shapes, and the tree
dispatcher consults ``TREE_ADULT``/``TREE_YOUNG`` for the new crowns.
"""

import math

from saphi_art import ink as K
from saphi_art.archetypes import (
    CX,
    SY,
    _ball,
    _calyx,
    _crown,
    _cubic,
    _pinnate,
    _stake,
    _star,
)
from saphi_art.ink import WOOD, WOOD_D, Ink, mix, polar, shade, tint


def _side(x: float) -> int:
    return -1 if x < 0 else 1


# --- Seedlings ---------------------------------------------------------------


def _sprout_needle_tuft(sp, p, out, rng):
    """Lavender seedling: a low silvery fan of short needles, no stalk —
    reads apart from rosemary's needle pair on a woody stem."""
    K.needles(
        out,
        p.leaf_d,
        [(CX + a * 0.05, SY - 1, a, 9 + (60 - abs(a)) * 0.06) for a in (-60, -30, 0, 30, 60)],
        2.6,
    )
    K.needles(
        out,
        p.leaf,
        [
            (CX + a * 0.05, SY - 2, a, 10 + (60 - abs(a)) * 0.05)
            for a in (-75, -45, -15, 15, 45, 75)
        ],
        2.4,
    )


def _sprout_cactus_nub(sp, p, out, rng):
    out.fill(p.leaf_d, K.ellipse_d(CX, SY - 7, 7, 8))
    out.fill(p.leaf, K.ellipse_d(CX - 1, SY - 8, 5.6, 7))
    out.line(tint(p.leaf, 0.4), f"M{CX - 2} {SY - 13}v9M{CX + 2} {SY - 14}v10", 0.8)
    out.dots("#EDE6D0", [(CX - 5, SY - 9), (CX + 5, SY - 10), (CX, SY - 15), (CX - 3, SY - 4)], 0.7)


def _sprout_pad(sp, p, out, rng):
    K.leaf(out, p.leaf, p.leaf_d, CX, SY - 1, -6, 20, 7, "round")
    K.leaf(out, p.leaf_l, p.leaf, CX - 2, SY - 18, 28, 11, 4.2, "round")
    out.dots("#EDE6D0", [(CX - 2, SY - 9), (CX + 3, SY - 13), (CX - 1, SY - 5)], 0.7)


SPROUTS = {
    "needle-tuft": _sprout_needle_tuft,
    "cactus-nub": _sprout_cactus_nub,
    "pad": _sprout_pad,
}

# --- Shrubs ------------------------------------------------------------------


def _jarilla(sp, p, stage, out, cls, rng):
    """Vase of thin dark stems; tiny paired olive leaves clustered on the
    upper half; yellow stars, then white woolly fruit balls."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    n = 8 if sc == 1 else 6
    tops, specs = [], []
    stems = ""
    for i in range(n):
        a = (i - (n - 1) / 2) / ((n - 1) / 2)  # -1..1
        h = (100 - abs(a) * 22) * sc
        p0, p3 = (CX + a * 3, SY), (CX + a * 40 * sc, SY - h)
        p1, p2 = (CX + a * 6, SY - h * 0.4), (CX + a * 30 * sc, SY - h * 0.75)
        stems += f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}"
        for t in (0.62, 0.8, 0.96):
            x, y = K.bez(p0, p1, p2, p3, t)
            ang = K.bez_tangent(p0, p1, p2, p3, t)
            specs += [(x, y, ang - 62, 3.6), (x, y, ang + 62, 3.6)]
        tops.append(p3)
    out.line(WOOD_D, stems, 1.4)
    out.z = 1
    # tiny paired leaflets: short round-capped strokes, dark under lit
    K.needles(out, p.leaf_d, [(x + 0.5, y + 0.6, a, ln) for x, y, a, ln in specs], 3)
    K.needles(out, p.leaf, specs, 2.4)
    out.z = 0
    heads = Ink()
    spots = [polar(x, y, rng(-120, 120), rng(2, 9)) for x, y in tops for _ in range(2)] + [
        ((x + CX) / 2 + rng(-4, 4), y + 18) for x, y in tops[1:-1:2]
    ]
    if stage == "flor":
        for x, y in spots[::5]:
            _star(heads, p.fl, p.fl_d, x, y, 3.8, ang=rng(0, 70), inner=0.5)
        rest = [pt for i, pt in enumerate(spots) if i % 5]
        heads.dots(p.fl_d, [(x + 0.4, y + 0.5) for x, y in rest], 2.4)
        heads.dots(p.fl, rest, 2)
    elif stage == "fruto":
        heads.dots(shade(p.fr, 0.18), [(x + 0.5, y + 0.6) for x, y in spots], 2.8)
        heads.dots(p.fr, spots, 2.4)
    out.group(cls, heads, z=2)


def _retamo(sp, p, stage, out, cls, rng):
    """Leafless broom: many straight bright-green rods rising almost
    vertically from a short woody base."""
    sc = 0.6 if stage == "crecimiento" else 1.0
    n = 23 if sc == 1 else 13
    out.fill(WOOD, K.taper([(CX, SY), (CX, SY - 10)], 6, 4))
    back, front, tips = "", "", []
    for i in range(n):
        a = (i - (n - 1) / 2) / ((n - 1) / 2)
        h = (108 - a * a * 30) * sc * rng(0.9, 1.04)
        x0 = CX + a * 4
        x1 = CX + a * 34 * sc
        seg = f"M{K.P(x0, SY - 9)}Q{K.P(x0 + a * 6, SY - h * 0.6)} {K.P(x1, SY - h)}"
        if i % 2:
            back += seg
        else:
            front += seg
        tips.append((x1, SY - h))
    out.line(p.leaf_d, back, 1.5)
    out.line(p.leaf, front, 1.6)
    heads = Ink()
    if stage == "flor":
        pts = [(x + rng(-2, 2), y + rng(3, 30)) for x, y in tips for _ in range(2)]
        for x, y in pts[::2]:
            _star(heads, p.fl, None, x, y, 2.8, ang=rng(0, 70), inner=0.45)
        heads.dots(p.fl, pts[1::2], 1.6)
    elif stage == "fruto":
        heads.fill(p.fr, "".join(K.ellipse_d(x, y + rng(4, 26), 1.8, 2.6) for x, y in tips[::2]))
    out.group(cls, heads, z=2)


def _zampa(sp, p, stage, out, cls, rng):
    """Dense silvery mound, wider than tall, textured with small fleshy
    leaves; cream fruiting bract clusters on top at madurez."""
    sc = 0.64 if stage == "crecimiento" else 1.0
    h = 70 * sc
    out.line(
        WOOD_D,
        "".join(f"M{CX + d * 0.2} {SY}l{K.nums(d * 0.6, -h * 0.4)}" for d in (-24, -8, 8, 24)),
        1.6,
    )
    mound = [
        (CX - 30 * sc, SY - h * 0.28, 13 * sc),
        (CX + 30 * sc, SY - h * 0.3, 13 * sc),
        (CX - 15 * sc, SY - h * 0.56, 16 * sc),
        (CX + 14 * sc, SY - h * 0.58, 16 * sc),
        (CX, SY - h * 0.74, 15 * sc),
        (CX, SY - h * 0.36, 16 * sc),
        (CX - 40 * sc, SY - h * 0.12, 8 * sc),
        (CX + 40 * sc, SY - h * 0.12, 8 * sc),
    ]
    out.z = 1
    K.blob(out, shade(p.leaf, 0.22), mound)
    # a felt of small fleshy leaves: silver dots in three tones, lit top-left
    dots = [polar(x, y, rng(-180, 180), r * rng(0.15, 0.92)) for x, y, r in mound for _ in range(9)]
    out.dots(p.leaf, dots, 3.4)
    out.dots(p.leaf_l, [(x - 0.8, y - 0.9) for x, y in dots[::2]], 2)
    out.z = 0
    heads = Ink()
    if stage == "flor":  # inconspicuous greenish-yellow flower tufts
        heads.dots(
            mix(p.leaf, "#D8D27A", 0.6),
            [polar(x, y, rng(-50, 50), r * 0.7) for x, y, r in mound[:6]],
            1.8,
        )
    elif stage == "fruto":
        pts = [polar(x, y, rng(-60, 60), r * 0.8) for x, y, r in mound[:6]]
        heads.dots(shade(p.fr, 0.2), [(x + 0.6, y + 0.6) for x, y in pts], 4.4)
        heads.dots(p.fr, pts, 3.8)
        heads.dots(tint(p.fr, 0.4), [(x - 1.2, y - 1.4) for x, y in pts], 1.2)
    out.group(cls, heads, z=2)


# --- Trees -------------------------------------------------------------------


def _feather_layer(out, p, rng, y, half, cx=CX, ry=(3, 4.2), glints=True):
    """One flattened layer of fine pinnate foliage (algarrobo, aguaribay)."""
    lumps, x = [], cx - half
    while x <= cx + half:
        e = 1 - ((x - cx) / (half + 6)) ** 2
        lumps.append((x, y + rng(-1.5, 1.5) - 3 * e, rng(5.5, 7), rng(*ry)))
        x += rng(7, 9)
    out.fill(p.leaf_b, "".join(K.ellipse_d(x + 1, yy + 1.6, rx, r) for x, yy, rx, r in lumps))
    out.fill(
        p.leaf,
        "".join(K.ellipse_d(x - 0.6, yy - 0.6, rx * 0.85, r * 0.8) for x, yy, rx, r in lumps),
    )
    if glints:
        out.line(
            p.leaf_l,
            "".join(
                f"M{K.P(x - 2, yy - r * 0.7)}l{K.P(rng(-2, 1), -2)}" for x, yy, _, r in lumps[::2]
            ),
            1.1,
        )
    return lumps


def _algarrobo(sp, p, stage, out, cls, rng):
    """Short leaning twisted trunk splitting low into spreading limbs; a
    flat, very wide parasol crown; yellow catkins; hanging straw pods."""
    tr = K.curve_pts((CX - 4, SY), (CX + 6, SY - 14), (CX - 8, SY - 26), (CX + 2, SY - 38), 6)
    out.fill(WOOD, K.taper(tr, 9, 6))
    out.fill(
        WOOD,
        K.taper([(CX + 2, SY - 36), (CX - 20, SY - 52), (CX - 44, SY - 62)], 5, 2)
        + K.taper([(CX + 2, SY - 36), (CX + 22, SY - 54), (CX + 46, SY - 64)], 5, 2)
        + K.taper([(CX + 2, SY - 38), (CX + 4, SY - 56), (CX - 2, SY - 70)], 4, 2),
    )
    out.fill(WOOD_D, K.taper(tr[1:5], 2.4, 1.4))
    out.z = 1
    _feather_layer(out, p, rng, SY - 70, 50)
    _feather_layer(out, p, rng, SY - 80, 36)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        d = ""
        for i in range(12):
            x = CX - 44 + i * 8 + rng(-2, 2)
            y = SY - 66 - (14 if i % 3 == 1 else 4) + rng(-2, 2)
            d += f"M{K.P(x, y)}l{K.P(rng(-1.5, 1.5), 7)}"
        heads.line(p.fl_d, d, 2.6)
        heads.line(p.fl, d, 1.8)
    elif stage == "fruto":
        d = ""
        for i, x in enumerate((-40, -26, -12, 4, 18, 32, 44)):
            x0, y0 = CX + x, SY - 62 + (i % 2) * 3
            bend = 4 if i % 2 else -4
            d += f"M{K.P(x0, y0)}q{K.nums(bend, 9, bend * 0.4, 20)}"
        heads.line(shade(p.fr, 0.2), d, 3.6)
        heads.line(p.fr, d, 2.6)
    out.group(cls, heads, z=2)


def _chanar(sp, p, stage, out, cls, rng):
    """Two or three slim green trunks with peeling tan bark, a small
    irregular glaucous crown; yellow pea flowers, orange drupes."""
    bark = "#8FA36A"
    for dx, top, lean in ((-6, 74, -10), (5, 82, 8), (0, 60, 2)):
        pts = K.curve_pts(
            (CX + dx, SY),
            (CX + dx + lean * 0.2, SY - 26),
            (CX + dx + lean * 0.6, SY - 50),
            (CX + dx + lean, SY - top),
            6,
        )
        out.fill(bark, K.taper(pts, 4.2, 2))
    out.fill(
        "#C9A878",
        "".join(
            K.ellipse_d(CX + x, SY - y, 1.4, 3)
            for x, y in ((-6, 18), (5, 30), (-8, 44), (8, 52), (1, 24))
        ),
    )
    out.z = 1
    crown = []
    for i in range(9):  # an irregular, open crown of small leafy clumps
        a = i * 2.4
        r = 22 * math.sqrt((i + 0.5) / 9)
        crown.append(
            (CX + 2 + r * math.cos(a) * 1.2, SY - 82 + r * math.sin(a) * 0.62, 7 - i * 0.14)
        )
    _crown(out, p, crown)
    out.z = 0
    heads = Ink()
    spots = [polar(x, y, rng(-160, 160), r * rng(0.3, 0.8)) for x, y, r in crown for _ in range(3)]
    if stage == "flor":
        heads.dots(p.fl_d, [(x + 0.5, y + 0.6) for x, y in spots], 2.8)
        heads.dots(p.fl, spots, 2.3)
    elif stage == "fruto":
        for x, y in spots[::2]:
            _ball(heads, p.fr, p.fr_d, p.fr_l, x, y + 4, 3.2)
    out.group(cls, heads, z=2)


def _aguaribay(sp, p, stage, out, cls, rng):
    """Gnarled dark trunk, rounded crown with long weeping curtains of
    fine leaflets; tiny cream flowers, pink peppercorn bunches."""
    tr = K.curve_pts((CX + 3, SY), (CX - 6, SY - 20), (CX + 6, SY - 36), (CX - 1, SY - 58), 7)
    out.fill(WOOD_D, K.taper(tr, 10, 5))
    out.fill(WOOD, K.taper(tr[1:6], 4, 2.4))
    out.fill(
        WOOD_D,
        K.taper([(CX - 1, SY - 56), (CX - 18, SY - 72), (CX - 30, SY - 80)], 4, 1.6)
        + K.taper([(CX - 1, SY - 56), (CX + 18, SY - 74), (CX + 30, SY - 82)], 4, 1.6),
    )
    out.z = 1
    _feather_layer(out, p, rng, SY - 96, 20, ry=(3.4, 4.6), glints=False)
    _feather_layer(out, p, rng, SY - 86, 32, ry=(3.4, 4.6), glints=False)
    hangs, specs, ends = "", [], []
    for i in range(7):
        x0 = CX - 36 + i * 12 + rng(-1.5, 1.5)
        y0 = SY - 86 + abs(i - 3) * 2
        ln = 26 + (3 - abs(i - 3)) * 6 + rng(-3, 3)
        dx = (i - 3) * 1.1
        hangs += f"M{K.P(x0, y0)}q{K.nums(dx * 1.4, ln * 0.5, dx, ln)}"
        ends.append((x0 + dx, y0 + ln))
        for k in range(1, 5):  # leaflets drooping along the curtain
            yy = y0 + ln * k / 4
            xx = x0 + dx * (k / 4) ** 2
            specs += [(xx, yy, 155, 5.4), (xx, yy, -155, 5.4)]
    out.line(p.stem, hangs, 0.9)
    K.needles(out, p.leaf_d, specs[::2], 2.2)
    K.needles(out, p.leaf, specs[1::2], 2.2)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        heads.dots(p.fl, [(x + rng(-2, 2), y - rng(4, 20)) for x, y in ends for _ in range(2)], 1.5)
    elif stage == "fruto":
        bunches = [(x, y - 6) for x, y in ends[1::2]]
        pts = [(x + dx, y + dy) for x, y in bunches for dx, dy in ((-1.8, 0), (1.8, 1), (0, 3.6))]
        heads.dots(p.fr_d, [(x + 0.4, y + 0.4) for x, y in pts], 1.9)
        heads.dots(p.fr, pts, 1.6)
    out.group(cls, heads, z=2)


def _palo_borracho(sp, p, stage, out, cls, rng):
    """Swollen green bottle trunk studded with prickles, branches up into a
    rounded crown of palmate leaves; big pink flowers, white floss pods."""
    trunk = "#6E9A5E"
    out.fill(
        trunk,
        f"M{CX - 9} {SY}c"
        + K.nums(-10, -14, -10, -34, -3, -48)
        + "l"
        + K.nums(1, -12)
        + "h8l"
        + K.nums(1, 12)
        + "c"
        + K.nums(7, 14, 7, 34, -3, 48)
        + "z",
    )
    out.fill(
        shade(trunk, 0.25),
        f"M{CX + 3} {SY - 48}c"
        + K.nums(7, 14, 7, 34, -3, 48)
        + "h-5c"
        + K.nums(6, -14, 5, -34, 0, -48)
        + "z",
    )
    out.fill(
        WOOD_D,
        "".join(
            f"M{K.P(CX + x, SY - y)}l{K.nums(1.6 * _side(x), 0.6, -0.4 * _side(x), -3)}z"
            for x, y in (
                (-11, 10),
                (-13, 22),
                (-10, 34),
                (9, 14),
                (12, 26),
                (8, 38),
                (-2, 18),
                (2, 30),
            )
        ),
    )
    out.fill(
        WOOD,
        K.taper([(CX - 2, SY - 58), (CX - 16, SY - 72), (CX - 26, SY - 84)], 4, 1.6)
        + K.taper([(CX + 2, SY - 58), (CX + 14, SY - 74), (CX + 24, SY - 86)], 4, 1.6)
        + K.taper([(CX, SY - 58), (CX + 1, SY - 76), (CX - 1, SY - 92)], 3.6, 1.6),
    )
    out.z = 1
    crown = [
        (CX - 28, SY - 86, 8),
        (CX - 16, SY - 96, 9),
        (CX - 2, SY - 102, 9.5),
        (CX + 13, SY - 98, 9),
        (CX + 27, SY - 88, 8),
        (CX - 10, SY - 84, 8),
        (CX + 8, SY - 84, 8),
    ]
    _crown(out, p, crown)
    rim = [
        polar(x, y, -60 + i * 22, r * 0.8) + (-60 + i * 22,)
        for i, (x, y, r) in enumerate(crown[:5])
    ]
    out.fill(p.leaf, "".join(K.lobed_d(x, y, a, 6.5, 5, 0.32, 240) for x, y, a in rim))
    out.z = 0
    heads = Ink()
    spots = [
        (CX - 28, SY - 92),
        (CX - 14, SY - 104),
        (CX + 4, SY - 108),
        (CX + 22, SY - 98),
        (CX - 2, SY - 92),
        (CX + 14, SY - 86),
        (CX - 18, SY - 84),
    ]
    if stage == "flor":
        for x, y in spots:
            _star(heads, p.fl, p.fl_d, x, y, 6.4, ang=rng(0, 70), inner=0.62)
        heads.dots("#F3E6C0", spots, 1.8)
    elif stage == "fruto":  # split pods spilling white floss
        heads.fill(p.leaf_d, "".join(K.ellipse_d(x - 2, y + 1, 2.2, 3.6) for x, y in spots[::2]))
        puffs = [(x + dx, y + dy) for x, y in spots for dx, dy in ((0, 2), (3, 0), (2.4, 4))]
        heads.dots(shade(p.fr, 0.14), [(x + 0.6, y + 0.8) for x, y in puffs], 3)
        heads.dots(p.fr, puffs, 2.6)
    out.group(cls, heads, z=2)


def _young_parasol(sp, p, out, rng):
    _stake(out, CX + 9, SY - 44)
    out.fill(WOOD, K.taper([(CX, SY), (CX + 3, SY - 22), (CX - 2, SY - 42)], 3.6, 1.6))
    out.fill(
        WOOD,
        K.taper([(CX - 2, SY - 40), (CX - 16, SY - 48)], 1.8, 1)
        + K.taper([(CX - 2, SY - 40), (CX + 14, SY - 50)], 1.8, 1),
    )
    out.z = 1
    for x, a in ((CX - 16, -70), (CX + 14, 70), (CX - 2, 0), (CX - 8, -30), (CX + 6, 34)):
        _pinnate(out, p, x, SY - 48, a, 16, 4, 2.4)
    out.z = 0


def _young_clump(sp, p, out, rng):
    _stake(out, CX + 9, SY - 46)
    for dx, top in ((-4, 58), (4, 50)):
        out.fill("#8FA36A", K.taper([(CX + dx, SY), (CX + dx * 1.5, SY - top)], 2.8, 1.4))
    out.z = 1
    _crown(out, p, [(CX - 6, SY - 58, 7), (CX + 6, SY - 52, 6.5), (CX, SY - 64, 6)])
    out.z = 0


def _young_weeping(sp, p, out, rng):
    _stake(out, CX + 8, SY - 52)
    out.fill(WOOD_D, K.taper([(CX, SY), (CX - 1, SY - 40), (CX + 1, SY - 72)], 3.6, 1.6))
    out.z = 1
    hangs, specs = "", []
    for x0, y0 in ((CX + 1, SY - 72), (CX, SY - 62), (CX, SY - 52), (CX, SY - 42)):
        for side in (-1, 1):
            hangs += f"M{K.P(x0, y0)}q{K.nums(side * 12, -2, side * 15, 18)}"
            ex, ey = x0 + side * 15, y0 + 18
            specs += [(ex - side * k * 1.5, ey - k * 5, side * 140, 7, 2.6) for k in range(4)]
    out.line(p.stem, hangs, 0.9)
    K.leaves(out, p.leaf, p.leaf_d, specs, "lanceolate")
    out.z = 0


def _young_bottle(sp, p, out, rng):
    _stake(out, CX + 10, SY - 40)
    out.fill(
        "#6E9A5E",
        f"M{CX - 5} {SY}c"
        + K.nums(-5, -10, -4, -22, 2, -30)
        + "h2c"
        + K.nums(6, 8, 7, 20, 2, 30)
        + "z",
    )
    out.fill(WOOD_D, f"M{CX - 6} {SY - 10}l-2 0 1.6-2zM{CX + 5} {SY - 16}l2 0-1.6-2z")
    out.line(WOOD, f"M{CX} {SY - 30}V{SY - 52}", 2)
    out.z = 1
    for x, y, a in (
        (CX - 12, SY - 52, -50),
        (CX + 12, SY - 54, 50),
        (CX, SY - 60, 0),
        (CX - 6, SY - 44, -80),
        (CX + 7, SY - 46, 80),
    ):
        out.fill(p.leaf, K.lobed_d(x, y, a, 8.5, 5, 0.36, 240))
        out.fill(p.leaf_d, K.lobed_d(x, y, a, 8.5, 5, 0.36, 240, half=True))
    out.z = 0


TREE_ADULT = {
    "parasol": _algarrobo,
    "clump": _chanar,
    "weeping": _aguaribay,
    "bottle": _palo_borracho,
}
TREE_YOUNG = {
    "parasol": _young_parasol,
    "clump": _young_clump,
    "weeping": _young_weeping,
    "bottle": _young_bottle,
}

# --- Cacti -------------------------------------------------------------------


def _column(out, p, x, y0, y1, w):
    """A ribbed cactus column from y0 (base) up to y1, rounded top."""
    r = w / 2
    out.fill(
        p.leaf_d,
        f"M{K.P(x - r, y0)}V{K.num(y1 + r)}a{K.nums(r, r)} 0 0 1 {K.num(w)} 0V{K.num(y0)}z",
    )
    out.fill(
        p.leaf,
        f"M{K.P(x - r, y0)}V{K.num(y1 + r)}a{K.nums(r, r)} 0 0 1 "
        f"{K.num(r * 1.2)}-{K.num(r * 0.9)}V{K.num(y0)}z",
    )
    ribs = "".join(
        f"M{K.P(x + dx, y0 - 2)}V{K.num(y1 + r * 0.8)}" for dx in (-r * 0.5, r * 0.15, r * 0.7)
    )
    out.line(tint(p.leaf, 0.35), ribs, 0.7)
    out.dots(
        "#EDE6D0",
        [
            (x + dx, yy)
            for dx in (-r * 0.5, r * 0.15, r * 0.7)
            for yy in range(int(y0) - 6, int(y1 + r), -7)
        ],
        0.55,
    )


def _arm(out, p, x, y, side, up, w):
    """Candelabra arm: out sideways, then up."""
    ex = x + side * (w + 6)
    out.fill(
        p.leaf_d,
        K.taper([(x, y), (x + side * (w * 0.6 + 3), y - 2), (ex, y - 8)], w * 0.8, w * 0.8),
    )
    _column(out, p, ex, y - 6, y - up, w * 0.8)


def _cardon(sp, p, stage, out, cls, rng):
    if stage == "crecimiento":
        _column(out, p, CX, SY, SY - 62, 12)
        return
    _column(out, p, CX, SY, SY - 118, 16)
    _arm(out, p, CX - 6, SY - 44, -1, 44, 13)
    _arm(out, p, CX + 6, SY - 58, 1, 42, 13)
    heads = Ink()
    tops = [(CX, SY - 118), (CX - 25, SY - 88), (CX + 25, SY - 100)]
    if stage == "flor":
        for x, y in tops:
            heads.fill(mix(p.fl, "#8AA06E", 0.35), f"M{K.P(x - 2, y + 4)}l{K.nums(-1, -8, 6, 0)}z")
            _star(
                heads,
                p.fl,
                mix(p.fl, "#C9C2A8", 0.5),
                x + 1,
                y - 7,
                7.5,
                ang=rng(0, 40),
                inner=0.7,
                n=8,
            )
            heads.dots("#E8D27A", [(x + 1, y - 7)], 2)
        heads.fill(p.fl, "".join(K.ellipse_d(x - 6, y + 2, 2.4, 4) for x, y in tops[:2]))
    elif stage == "fruto":
        for x, y in tops:
            _ball(heads, p.fr, p.fr_d, p.fr_l, x + 3, y - 1, 4.4)
            _ball(heads, p.fr, p.fr_d, p.fr_l, x - 4, y + 3, 3.6)
    out.group(cls, heads, z=2)


def _tuna(sp, p, stage, out, cls, rng):
    """Stacked oval pads (each joint a new pad); yellow cups on the rims,
    red tunas at harvest."""
    pads = [(CX, SY - 1, 2, 30, 11)]
    if stage == "crecimiento":
        pads += [(CX - 4, SY - 26, -62, 24, 9), (CX + 5, SY - 26, 58, 22, 8.5)]
    else:
        pads += [
            (CX - 3, SY - 29, -40, 28, 10.5),
            (CX + 4, SY - 29, 36, 28, 10.5),
            (CX - 19, SY - 50, -24, 24, 9),
            (CX - 21, SY - 50, -78, 22, 8.5),
            (CX + 20, SY - 52, 14, 26, 9.5),
            (CX + 22, SY - 51, 70, 20, 8),
            (CX + 2, SY - 54, -6, 24, 9),
        ]
    tips = []
    for x, y, a, ln, w in pads:
        tip = K.leaf(out, p.leaf, p.leaf_d, x, y, a, ln, w, "round")
        tips.append((tip, a, x, y, ln))
    are = []
    for _tip, a, x, y, ln in tips:
        for t, off in ((0.3, -3), (0.5, 3), (0.7, -2), (0.45, -6), (0.62, 6)):
            bx, by = polar(x, y, a, ln * t)
            are.append(polar(bx, by, a + 90, off))
    out.dots("#F0EAD2", are, 0.7)
    heads = Ink()
    rims = [polar(tx, ty, a + d, 1) for (tx, ty), a, *_ in tips[-5:] for d in (-40, 30)]
    if stage == "flor":
        for x, y in rims[::2]:
            K.leaves(heads, p.fl, p.fl_d, [(x, y, a, 6, 3.6) for a in (-40, 0, 40)], "petal")
    elif stage == "fruto":
        for x, y in rims:
            heads.fill(p.fr_d, K.ellipse_d(x + 0.6, y - 3, 3.6, 4.6))
            heads.fill(p.fr, K.ellipse_d(x, y - 3.6, 3, 4))
        heads.dots(p.fr_l, [(x - 1, y - 5) for x, y in rims], 0.8)
    out.group(cls, heads, z=2)


# --- Perennials --------------------------------------------------------------


def _verbena(sp, p, stage, out, cls, rng):
    """Low creeping mat of cut leaves; flat-topped lilac clusters on short
    upright stems."""
    sc = 0.7 if stage == "crecimiento" else 1.0
    runners = ""
    leaves = []
    for side in (-1, 1):
        for k, (reach, lift) in enumerate(((44, 6), (34, 14), (22, 22))):
            ex, ey = CX + side * reach * sc, SY - 3 - lift * sc
            mid = (CX + side * reach * 0.5 * sc, SY - 4 - lift * 0.9 * sc)
            runners += f"M{CX} {SY - 2}Q{K.P(*mid)} {K.P(ex, ey)}"
            for t in (0.4, 0.7, 1.0):
                lx = CX + side * reach * sc * t
                ly = SY - 3 - lift * sc * t
                leaves.append((lx, ly, side * (60 - k * 12) + rng(-10, 10)))
    out.line(p.stem, runners, 1.3)
    for x, y, a in leaves:
        out.fill(p.leaf, K.lobed_d(x, y, a, 7.5 * sc + 1, 3, 0.3, 150))
    heads = Ink()
    if stage in ("flor", "fruto"):
        cl = [(CX - 26, SY - 34), (CX - 8, SY - 44), (CX + 12, SY - 42), (CX + 30, SY - 32)]
        heads.line(
            p.stem,
            "".join(f"M{K.P(x * 0.3 + CX * 0.7, SY - 12)}L{K.P(x, y + 3)}" for x, y in cl),
            1.1,
        )
        if stage == "flor":
            for x, y in cl:
                pts = [
                    (x + dx, y + dy)
                    for dx, dy in (
                        (-6, 1),
                        (-3, -2.6),
                        (0, -3.6),
                        (3, -2.6),
                        (6, 1),
                        (-3, 2),
                        (3, 2),
                        (0, 0),
                    )
                ]
                heads.dots(p.fl_d, [(px + 0.5, py + 0.6) for px, py in pts], 2.6)
                heads.dots(p.fl, pts, 2.2)
                heads.dots(tint(p.fl, 0.6), pts, 0.6)
        else:
            heads.line(
                p.fr,
                "".join(
                    f"M{K.P(x - 1, y + 2)}l{K.nums(1, -9)}M{K.P(x + 3, y + 2)}l{K.nums(1, -7)}"
                    for x, y in cl
                ),
                2,
            )
    out.group(cls, heads, z=2)


def _salvia_nativa(sp, p, stage, out, cls, rng):
    """Rounded, much-branched subshrub of small grey-green leaves; loose
    sprays of small blue two-lipped flowers all over the dome."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    tips, specs = [], []
    d = ""
    for i in range(7):
        a = -66 + i * 22
        ln = (60 - abs(a) * 0.18) * sc
        x1, y1 = polar(CX, SY - 2, a, ln)
        mx, my = polar(CX, SY - 2, a * 0.6, ln * 0.55)
        d += f"M{CX} {SY - 2}Q{K.P(mx, my)} {K.P(x1, y1)}"
        for t in (0.55, 0.9):
            x = CX + (x1 - CX) * t
            y = SY - 2 + (y1 - SY + 2) * t - math.sin(t * math.pi) * 4
            specs += [(x, y, a - 70, 7.5 * sc + 1.5, 3.6), (x, y, a + 70, 7.5 * sc + 1.5, 3.6)]
        tips.append((x1, y1, a))
    out.line(WOOD_D, d, 1.3)
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    heads = Ink()
    if stage in ("flor", "fruto"):
        flo = []
        for x, y, a in tips:
            for k in range(4):
                fx, fy = polar(x, y, a + (k - 1.5) * 26, 4 + k * 2.5)
                flo.append((fx, fy, a + (k - 1.5) * 26))
        if stage == "flor":
            heads.dots(p.fl_d, [polar(x, y, a, 1.6) for x, y, a in flo], 2)
            heads.dots(p.fl, [(x, y) for x, y, _ in flo], 1.9)
        else:
            heads.dots(p.fr, [(x, y) for x, y, _ in flo], 1.5)
    out.group(cls, heads, z=2)


# --- Vegetables --------------------------------------------------------------


def _aji(sp, p, stage, out, cls, rng):
    """Tall, narrow, many-branched bush with slim leaves; cream flowers;
    slim orange chilies hanging all the way up."""
    sc = 0.74 if stage == "crecimiento" else 1.0
    w = 0.55 if stage == "crecimiento" else 1.0
    h = 112 * sc
    out.fill(p.stem, K.taper([(CX, SY), (CX + 1, SY - h * 0.45)], 3.4, 2.4))
    specs, nodes = [], []
    d = ""
    for i, (tx, frac) in enumerate(
        ((-14, 0.75), (-5, 1.0), (6, 0.95), (15, 0.7), (-10, 0.5), (11, 0.55))
    ):
        p0 = (CX, SY - h * 0.3 - i * 3)
        p3 = (CX + tx * w, SY - h * frac)
        p1, p2 = (CX + tx * 0.2, p0[1] - 12), (p3[0], p3[1] + 12)
        d += f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}"
        for t in (0.5, 0.95):
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            specs += [(x, y, a - 58, 14, 3.6), (x, y, a + 58, 13, 3.4)]
            nodes.append((x, y))
    out.line(p.stem, d, 1.6)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "lanceolate")
    out.z = 0
    heads = Ink()
    spots = nodes[1::3] + nodes[2::5]
    if stage == "flor":
        for x, y in spots[:7]:
            _star(heads, p.fl, mix(p.fl, "#A9B48A", 0.6), x, y + 3, 3.4, ang=180, inner=0.55)
        heads.dots("#9AB05A", [(x, y + 3) for x, y in spots[:7]], 0.9)
    elif stage == "fruto":
        chil = [(x + rng(-1, 1), y + 2) for x, y in spots[:9]]
        K.leaves(
            heads,
            p.fr,
            p.fr_d,
            [(x, y, 180 + rng(-14, 14), 15, 2.6) for x, y in chil],
            "lanceolate",
        )
        heads.dots(p.leaf_d, chil, 1.2)
    out.group(cls, heads, z=2)


def _berenjena(sp, p, stage, out, cls, rng):
    """Low wide bush of big wavy grey-green leaves; purple stars with a
    yellow eye; big glossy dark eggplants under a green cap."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    out.fill(p.stem, K.taper([(CX, SY), (CX, SY - 22 * sc)], 4.4, 3.4))
    specs = []
    for i, (a, ln, w) in enumerate(
        (
            (-74, 34, 14),
            (-46, 38, 15),
            (-16, 36, 14),
            (14, 37, 14),
            (44, 38, 15),
            (72, 33, 13),
            (-30, 26, 11),
            (30, 26, 11),
        )
    ):
        r0 = 10 if i < 6 else 18
        x, y = polar(CX, SY - 20 * sc, a, r0 * sc)
        specs.append((x, y, a * 0.9, ln * sc, w * sc * 0.75))
    out.line(p.stem, "".join(f"M{CX} {K.num(SY - 20 * sc)}L{K.P(x, y)}" for x, y, *_ in specs), 1.8)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "round")
    out.line(
        tint(p.leaf, 0.22),
        "".join(f"M{K.P(x, y)}L{K.P(*polar(x, y, a * 0.9, ln * 0.8))}" for x, y, a, ln, _ in specs),
        0.9,
    )
    out.z = 0
    heads = Ink()
    spots = [(CX - 24, SY - 34), (CX + 22, SY - 36), (CX - 2, SY - 48)]
    if stage == "flor":
        for x, y in spots:
            _star(heads, p.fl, p.fl_d, x, y, 6, ang=rng(0, 30), inner=0.55)
        heads.dots("#F0C83A", spots, 1.8)
    elif stage == "fruto":  # big glossy eggplants hanging under the leaves
        for x, y in ((CX - 22, SY - 40), (CX + 20, SY - 42), (CX - 1, SY - 46)):
            heads.fill(
                p.fr_d,
                f"M{K.P(x - 6, y)}c"
                + K.nums(-4, 10, -3, 30, 6, 32)
                + "c"
                + K.nums(9, 1, 11, -20, 6, -32)
                + "z",
            )
            heads.fill(
                p.fr,
                f"M{K.P(x - 6, y)}c"
                + K.nums(-4, 10, -3, 27, 4, 29)
                + "c"
                + K.nums(5, 0, 6, -18, 2, -29)
                + "z",
            )
            heads.fill(tint(p.fr, 0.5), K.ellipse_d(x - 4.4, y + 12, 1, 5))
            _calyx(heads, p.leaf_d, x - 0.6, y + 0.5, 6)
    out.group(cls, heads, z=2)


def _zapallo(sp, p, stage, out, cls, rng):
    """A runner trailing along the soil to one side, big palmate leaves on
    upright stalks, tendrils; orange flowers; a big ribbed pumpkin."""
    young = stage == "crecimiento"
    reach = 50 if young else 52
    out.line(p.stem, f"M{CX - 10} {SY - 2}Q{CX + 10} {SY - 6} {CX + reach} {SY - 4}", 2)
    lv = [(-10, 28, 15), (6, 34, 16), (22, 30, 15), (38, 24, 13), (52, 20, 12)]
    lv = [(22, 24, 12), (36, 22, 11.5), (50, 18, 10)] if young else lv
    stalks = ""
    out.z = 1
    for dx, h, r in lv:
        x0 = CX + dx
        x1, y1 = x0 - 4, SY - h
        stalks += f"M{K.P(x0, SY - 4)}Q{K.P(x0 + 2, SY - h * 0.6)} {K.P(x1, y1)}"
        out.fill(p.leaf, K.lobed_d(x1, y1, -10, r, 5, 0.55, 250))
        out.fill(p.leaf_d, K.lobed_d(x1, y1, -10, r, 5, 0.55, 250, half=True))
    out.line(p.stem, stalks, 1.6, z=0)
    out.line(p.stem, f"M{CX + reach} {SY - 4}q6-2 6-8q0-4-4-3q-2 1 0 3", 0.9)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        fl = ((CX - 22, SY - 20), (CX + 16, SY - 46), (CX + 44, SY - 36))
        for x, y in fl:
            _star(heads, p.fl, p.fl_d, x, y, 9, ang=12, inner=0.62)
        heads.dots(mix(p.fl, "#B85A10", 0.5), fl, 2.2)
    elif stage == "fruto":
        x, y, rx, ry = CX - 22, SY - 13, 20, 13
        heads.fill(p.fr_d, K.ellipse_d(x, y, rx, ry))
        heads.fill(p.fr, K.ellipse_d(x - 1.6, y - 1.4, rx * 0.88, ry * 0.86))
        heads.line(
            shade(p.fr, 0.2),
            "".join(
                f"M{K.P(x + dx, y - ry * 0.9 + abs(dx) * 0.12)}"
                f"q{K.nums(dx * 0.35, ry, 0, ry * 1.8)}"
                for dx in (-10, -4, 3, 9)
            ),
            1,
        )
        heads.fill(p.fr_l, K.ellipse_d(x - 8, y - 5, 2.4, 1.4))
        heads.line(WOOD, f"M{x} {K.num(y - ry + 1)}l2-4", 2.4)
    out.group(cls, heads, z=2)


def _acelga(sp, p, stage, out, cls, rng):
    """Upright vase of big glossy dark leaves on thick white ribs; bolts
    into a tall green spike in its second year (flor)."""
    sc = {"crecimiento": 0.68, "flor": 0.9, "fruto": 1.08}[stage]
    rib = "#F2EEE0"
    specs, ribs, veins = [], "", ""
    for a, ln in ((-44, 50), (-26, 60), (-9, 66), (8, 64), (25, 58), (43, 48)):
        x0, y0 = CX + a * 0.1, SY - 1
        bx, by = polar(x0, y0, a, ln * 0.34 * sc)
        tx, ty = polar(x0, y0, a, ln * 0.9 * sc)
        ribs += f"M{K.P(x0, y0)}L{K.P(tx, ty)}"
        specs.append((bx, by, a, ln * 0.66 * sc, 15 * sc))
        for t in (0.5, 0.66, 0.8):  # pale side veins: the blistered leaf
            vx, vy = polar(x0, y0, a, ln * t * sc)
            for s in (-1, 1):
                ex, ey = polar(vx, vy, a + s * 50, 6 * sc)
                veins += f"M{K.P(vx, vy)}L{K.P(ex, ey)}"
    K.leaves(out, p.leaf, p.leaf_d, specs, "round")
    out.line(tint(p.leaf, 0.3), veins, 0.8)
    out.line(rib, ribs, 3.2 * sc)
    heads = Ink()
    if stage == "flor":
        _cubic(
            out, p.leaf_d, (CX, SY - 30), (CX + 1, SY - 60), (CX - 2, SY - 90), (CX, SY - 116), 2.4
        )
        cl = [(CX + (3 if i % 2 else -3), SY - 70 - i * 6) for i in range(8)]
        heads.dots(p.fl_d, [(x + 0.5, y + 0.5) for x, y in cl], 2.4)
        heads.dots(p.fl, cl, 2)
    out.group(cls, heads, z=2)


# --- Aromatics ---------------------------------------------------------------


def _perejil(sp, p, stage, out, cls, rng):
    """Dense, slightly ragged dome of thin stalks, each tipped with a trio
    of flat toothed leaflets; bolts into yellow-green umbels (2nd year)."""
    sc = {"crecimiento": 0.8, "flor": 0.9, "fruto": 1.05}[stage]
    n = 10 if stage != "crecimiento" else 7
    fan = 70 if stage != "crecimiento" else 26
    stalks = ""
    tips = []
    for i in range(n):
        a = (i - (n - 1) / 2) / ((n - 1) / 2) * fan + rng(-6, 6)
        ln = (42 - abs(a) * 0.16) * sc * rng(0.72, 1.05)
        x, y = polar(CX, SY - 2, a, ln)
        mx, my = polar(CX, SY - 2, a * 0.7, ln * 0.55)
        stalks += f"M{CX} {SY - 2}Q{K.P(mx, my)} {K.P(x, y)}"
        tips.append((x, y, a + rng(-15, 15)))
    out.line(p.stem, stalks, 1)
    lit, dark = "", ""
    for i, (x, y, a) in enumerate(tips):
        r = 6.4 * sc + 1.6
        for d in (-52, 0, 52):
            lx, ly = polar(x, y, a + d, 2.6)
            if i % 3:
                lit += K.lobed_d(lx, ly, a + d, r, 3, 0.42, 160)
            else:
                dark += K.lobed_d(lx, ly, a + d, r, 3, 0.42, 160)
    out.fill(p.leaf_d, dark)
    out.fill(p.leaf, lit)
    heads = Ink()
    if stage == "flor":
        top = SY - 104
        _cubic(out, p.stem, (CX, SY - 20), (CX - 2, SY - 50), (CX + 2, SY - 80), (CX, top + 8), 1.6)
        ends = [polar(CX, top + 8, -64 + j * 21, 13) for j in range(7)]
        heads.line(p.stem, "".join(f"M{CX} {top + 8}L{K.P(*e)}" for e in ends), 0.7)
        heads.dots(p.fl_d, [(x + 0.4, y + 0.4) for x, y in ends], 2.2)
        heads.dots(p.fl, ends, 1.8)
    out.group(cls, heads, z=2)


def _oregano(sp, p, stage, out, cls, rng):
    """Low bushy mound: many short leaning stems packed with small round
    leaves; flat dusty-pink flower heads just above (corymbs)."""
    sc = 0.66 if stage == "crecimiento" else 1.0
    n = 9 if sc == 1 else 7
    d, lv, tops = "", [], []
    for i in range(n):
        a = (i - (n - 1) / 2) / ((n - 1) / 2) + rng(-0.08, 0.08)
        h = (54 - abs(a) * 26) * sc * rng(0.85, 1.08)
        x0 = CX + a * 10
        x1, y1 = CX + a * 40 * sc + rng(-3, 3), SY - h
        d += f"M{K.P(x0, SY - 1)}Q{K.P(x0 + a * 10 * sc, SY - h * 0.7)} {K.P(x1, y1)}"
        for t in (0.45, 0.75, 1.0):
            x = x0 + (x1 - x0) * t * t
            y = SY - 1 - h * t
            lv += [(x - 2.6, y + rng(-1, 1)), (x + 2.6, y + rng(-1, 1))]
        tops.append((x1, y1))
    out.line(p.stem, d, 1.1)
    out.dots(p.leaf_d, [(x + 0.5, y + 0.6) for x, y in lv], 3)
    out.dots(p.leaf, lv, 2.5)
    heads = Ink()
    if stage in ("flor", "fruto"):
        c = p.fl if stage == "flor" else p.fr
        cl = []
        for x, y in tops[::2]:
            cl += [
                (x + dx, y - 5 + dy)
                for dx, dy in (
                    (-4, 0.6),
                    (-1.4, -1),
                    (1.4, -1),
                    (4, 0.6),
                    (-2.6, 2.4),
                    (0, 1),
                    (2.6, 2.4),
                )
            ]
        heads.dots(shade(c, 0.22), [(x + 0.5, y + 0.6) for x, y in cl], 2)
        heads.dots(c, cl, 1.6)
    out.group(cls, heads, z=2)


def _tomillo(sp, p, stage, out, cls, rng):
    """Tiny woody dome, wider than tall: wiry brown twigs under a dense,
    fine grey-green leaf felt, dusted with pale pink flowers. Young plants
    spread as a low mat first (and so read apart from a young lavender)."""
    sc = 0.5 if stage == "crecimiento" else 1.0
    w, h = (50, 16) if stage == "crecimiento" else (44, 36)
    twigs = "".join(
        f"M{K.P(CX + a * 4, SY)}Q{K.P(CX + a * 14 * sc, SY - h * 0.5)} "
        f"{K.P(CX + a * w * 0.9, SY - h * (1 - a * a * 0.55))}"
        for a in (-1, -0.6, -0.25, 0.25, 0.6, 1)
    )
    out.line(WOOD, twigs, 1.2)
    lv = []
    m = 70 if sc == 1 else 44
    for i in range(m):
        ang = math.pi * (0.04 + 0.92 * ((i * 0.618) % 1))
        rr = math.sqrt(0.12 + 0.88 * (i + 0.5) / m)
        lv.append((CX - math.cos(ang) * w * rr, SY - 3 - math.sin(ang) * h * rr))
    out.dots(p.leaf_d, [(x + 0.4, y + 0.5) for x, y in lv], 2.6)
    out.dots(p.leaf, lv, 2)
    heads = Ink()
    if stage in ("flor", "fruto"):
        c = p.fl if stage == "flor" else p.fr
        pts = []
        for i in range(18):
            ang = math.pi * (0.1 + 0.8 * i / 17)
            pts.append((CX - math.cos(ang) * w * 0.94, SY - 4 - math.sin(ang) * h * 1.02))
            if i % 2:
                pts.append((CX - math.cos(ang) * w * 0.66, SY - 4 - math.sin(ang) * h * 0.74))
        heads.dots(shade(c, 0.2), [(x + 0.4, y + 0.4) for x, y in pts], 1.9)
        heads.dots(c, pts, 1.6)
    out.group(cls, heads, z=2)


def _ciboulette(sp, p, stage, out, cls, tip):
    """Dense clump of many thin hollow quills; pink pompoms on stems
    slightly above the leaves."""
    subs = [Ink(), Ink(), Ink()] if tip else [out, out, out]
    sc = 0.66 if stage == "crecimiento" else 1.0
    n = 17 if sc == 1 else 13
    spread = 16 if sc == 1 else 30
    for i in range(n):
        a = (i - (n - 1) / 2) / ((n - 1) / 2)
        ln = (64 - abs(a) * 16) * sc if sc == 1 else 36 - abs(a) * 14
        d = f"M{K.P(CX + a * 7, SY - 1)}q{K.nums(a * 6, -ln * 0.6, a * spread, -ln)}"
        subs[i % 3].line(p.leaf if i % 2 else p.leaf_d, d, 1.6)
    if tip:
        for i, sub in enumerate(subs):
            out.group(f"{tip}{'abc'[i]}", sub)
    heads = Ink()
    if stage in ("flor", "fruto"):
        hd = [(CX - 14, SY - 72), (CX + 2, SY - 80), (CX + 16, SY - 70)]
        heads.line(
            p.leaf_d,
            "".join(f"M{K.P(x * 0.4 + CX * 0.6, SY - 2)}L{K.P(x, y + 4)}" for x, y in hd),
            1.3,
        )
        c = p.fl if stage == "flor" else p.fr
        for x, y in hd:
            ball = [
                (
                    x + 4.6 * math.sqrt((j + 0.5) / 12) * math.cos(j * 2.4),
                    y + 4.6 * math.sqrt((j + 0.5) / 12) * math.sin(j * 2.4),
                )
                for j in range(12)
            ]
            heads.dots(shade(c, 0.25), [(x + 0.6, y + 0.6)], 5.4)
            heads.dots(c, ball, 1.7)
    out.group(cls, heads, z=2)


DRAW_KEY = {
    "larrea-divaricata": _jarilla,
    "bulnesia-retama": _retamo,
    "atriplex-lampa": _zampa,
    "leucostele-terscheckii": _cardon,
    "opuntia-ficus-indica": _tuna,
    "glandularia-perakii": _verbena,
    "salvia-gilliesii": _salvia_nativa,
    "capsicum-baccatum": _aji,
    "solanum-melongena": _berenjena,
    "cucurbita-maxima": _zapallo,
    "beta-vulgaris-var-cicla": _acelga,
    "petroselinum-crispum": _perejil,
    "origanum-vulgare": _oregano,
    "thymus-vulgaris": _tomillo,
}
# drawers that animate leaf tips take the tip class instead of rng
DRAW_KEY_TIPS = {
    "allium-schoenoprasum": _ciboulette,
}

# demo-v4: the Mendoza trees, potato, blueberry and grapevine.
from saphi_art.species_nursery import DRAW_KEY_NURSERY  # noqa: E402
from saphi_art.species_v4 import DRAW_KEY_V4  # noqa: E402
from saphi_art.species_vivero import DRAW_KEY_VIVERO  # noqa: E402

DRAW_KEY.update(DRAW_KEY_V4)
DRAW_KEY.update(DRAW_KEY_NURSERY)
DRAW_KEY.update(DRAW_KEY_VIVERO)
