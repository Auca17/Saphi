"""Archetype bodies: how each species is built at each growth stage (v2).

Canvas: viewBox 0 0 120 150, soil line at SY, plant centered on CX.
Stage grammar (docs/plant-art.md):

- ``brote``       seedling: cotyledons / first true leaves, ~20-35 units tall
- ``crecimiento`` juvenile: the species' real leaf form and habit at about
                  half to two thirds of the adult, no flowers (trees: a
                  young sapling on a nursery stake, never a small adult)
- ``flor``        the full adult in bloom
- ``fruto``       harvest (Cosecha) or seed/dry stage (Madurez)

Paint goes through ``ink.Ink`` (merged two-tone paths) except where a
test or the top view relies on the transform primitives in ``parts``
(carrot fronds, rosemary flowers). Flowers/seed heads sit in the ``cls``
group so they trail the stems in the wind; leaves of fluttery species are
split across the three ``tip`` groups.
"""

import math
import zlib

from saphi_art import ink as K
from saphi_art.ink import WOOD, WOOD_D, WOOD_L, Ink, mix, polar, shade, tint
from saphi_art.parts import flower, leaf

CX = 60
SY = 136


def _rng(sp, stage):
    """Deterministic jitter stream: placement varies per species/stage."""
    x = zlib.crc32(f"{sp.key}:{stage}".encode())

    def u(a: float = 0.0, b: float = 1.0) -> float:
        nonlocal x
        x = (x * 1103515245 + 12345) % 2**31
        return a + (b - a) * x / 2**31

    return u


class Pal:
    """Per-species palette derived from the descriptor colors."""

    def __init__(self, sp):
        self.leaf = sp.leaf_color
        self.leaf_d = shade(sp.leaf_color, 0.3)
        self.leaf_b = shade(sp.leaf_color, 0.45)  # back-layer / crown shade
        self.leaf_l = tint(sp.leaf_color, 0.3)
        self.stem = shade(sp.leaf_color, 0.4)
        self.fl = sp.flower_color
        self.fl_d = shade(sp.flower_color, 0.28)
        self.fl_l = tint(sp.flower_color, 0.5)
        self.fr = sp.fruit_color
        self.fr_d = shade(sp.fruit_color, 0.3)
        self.fr_l = tint(sp.fruit_color, 0.55)


def _cubic(ink, color, p0, p1, p2, p3, w, z=None):
    ink.line(
        color,
        f"M{K.P(*p0)}c"
        + K.nums(*(v - o for q in (p1, p2, p3) for v, o in zip(q, p0, strict=True))),
        w,
        z,
    )


def _seg(ink, color, a, b, w, z=None):
    ink.line(color, f"M{K.P(*a)}l{K.P(b[0] - a[0], b[1] - a[1])}", w, z)


def _tips(tip):
    """Three sub-buffers for the phase-staggered leaf-tip flutter groups."""
    return [Ink(), Ink(), Ink()] if tip else None


def _flush_tips(ink, tip, subs):
    if tip:
        for i, sub in enumerate(subs):
            ink.group(f"{tip}{'abc'[i]}", sub)


# --- Flower / fruit painters ----------------------------------------------------


def _star(ink, c, cd, x, y, r, ang=0, inner=0.42, n=5):
    pts = []
    for i in range(2 * n):
        a = math.radians(ang + i * 180 / n)
        rr = r if i % 2 == 0 else r * inner
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    ink.fill(c, K.poly_d(pts))
    if cd:
        ink.fill(cd, K.poly_d([(x, y)] + pts[n - 1 : n + 3]))


def _ball(ink, c, cd, cl, x, y, r):
    """Shaded sphere: shade disk, lit disk nudged up-left, a small glint."""
    ink.dots(cd, [(x, y)], r)
    ink.dots(c, [(x - r * 0.14, y - r * 0.16)], r * 0.84)
    ink.dots(cl, [(x - r * 0.4, y - r * 0.42)], r * 0.22)


def _calyx(ink, color, x, y, r):
    _star(ink, color, None, x, y, r, ang=18, inner=0.3)


def _crown(out, p, lumps, light=True):
    """Crown mass lit from the upper left: dark lumps, lit lumps nudged
    up-left (so each keeps a shade crescent), then leaf-shaped glints on
    the sunny side and leaves breaking the rim, so it reads as foliage
    rather than bubbles."""
    K.blob(out, p.leaf_b, lumps)
    K.blob(out, p.leaf, [(x - r * 0.12, y - r * 0.16, r * 0.84) for x, y, r in lumps])
    if not light:
        return
    mx = sum(x for x, _, _ in lumps) / len(lumps)
    my = sum(y for _, y, _ in lumps) / len(lumps)
    glints, rim = [], []
    for i, (x, y, r) in enumerate(lumps):
        if r < 5:
            continue
        a = -40 + 25 * (i % 3)
        glints.append((x - r * 0.38, y - r * 0.2, a, r * 0.5, r * 0.2))
        out_a = math.degrees(math.atan2(x - mx, -(y - my) * 1.4))
        bx, by = polar(x, y, out_a, r * 0.72)
        rim.append((bx, by, out_a + 25 * (1 if i % 2 else -1), r * 0.55, r * 0.24))
    K.leaves(out, p.leaf, None, rim, "ovate")
    K.leaves(out, p.leaf_l, None, glints, "ovate")


# --- Seedlings ---------------------------------------------------------------------


def sprout(sp, p, out, rng):
    k = sp.sprout
    st = (CX, SY)
    from saphi_art.species_ar import SPROUTS

    if k in SPROUTS:
        SPROUTS[k](sp, p, out, rng)
    elif k == "needle-pair":
        _cubic(out, p.stem, st, (CX - 1, SY - 8), (CX + 1, SY - 14), (CX, SY - 22), 2)
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 20, a, 13, 2.8) for a in (-36, 36)]
            + [(CX, SY - 12, a, 11, 2.6) for a in (-64, 64)]
            + [(CX, SY - 22, 0, 11, 2.6)],
            "needle",
        )
    elif k == "strap":
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 1, -5, 36, 3.4), (CX + 2, SY - 1, 16, 24, 3)],
            "strap",
            bend=0.05,
        )
    elif k == "strap-clump":
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 1, a, ln, 4.6) for a, ln in ((-36, 22), (-12, 32), (10, 30), (34, 21))],
            "strap",
            bend=0.12,
        )
    elif k == "blade":
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 1, -4, 38, 4), (CX + 1, SY - 6, 42, 24, 3.6)],
            "strap",
            bend=0.1,
        )
    elif k == "thread-tuft":
        out.line(
            p.leaf,
            "".join(
                f"M{CX} {SY - 1}q{K.nums(a * 0.3, -13, a, -25 + abs(a) * 0.6)}"
                for a in (-14, -9, -4, 0, 4, 9, 14)
            ),
            1.2,
        )
    elif k == "kidney":
        _cubic(out, p.stem, st, (CX - 2, SY - 10), (CX + 8, SY - 14), (CX + 4, SY - 22), 2.6)
        K.leaves(out, p.leaf, p.leaf_d, [(CX + 4, SY - 21, a, 12, 6.5) for a in (-70, 70)], "round")
        K.leaf(out, p.leaf_l, p.leaf, CX + 4, SY - 22, 0, 9, 4.6, "heart")
    elif k == "oval":
        _cubic(out, p.stem, st, (CX, SY - 5), (CX, SY - 10), (CX, SY - 15), 2.6)
        K.leaves(out, p.leaf_l, p.leaf, [(CX, SY - 15, a, 17, 7.5) for a in (-72, 72)], "ovate")
        out.fill(p.leaf, K.lobed_d(CX, SY - 17, 0, 7, 5, 0.6, 220))
    elif k == "narrow-true":
        _cubic(out, p.stem, st, (CX - 1, SY - 8), (CX + 2, SY - 15), (CX, SY - 22), 2)
        K.leaves(
            out, p.leaf_l, p.leaf, [(CX, SY - 15, a, 12, 2.6) for a in (-70, 70)], "lanceolate"
        )
        _pinnate(out, p, CX, SY - 22, -10, 13, 2, 2.6)
    elif k == "feathery":
        for a, s in ((-32, 0.95), (30, 0.95), (-4, 0.8)):
            out.raw(leaf("feathery", p.leaf, CX, SY - 1, a, s), native=True)
    elif k == "rosette":
        K.leaves(
            out, p.leaf, p.leaf_d, [(CX, SY - 1, a, 13, 7) for a in (-64, -30, 30, 64)], "round"
        )
        K.leaves(out, p.leaf_l, p.leaf, [(CX, SY - 1, a, 12, 6) for a in (-10, 12)], "round")
    elif k == "pair":
        _cubic(out, p.stem, st, (CX - 1, SY - 7), (CX + 1, SY - 13), (CX, SY - 19), 2.2)
        prof = "lanceolate" if sp.leaf_shape == "lanceolate" else "ovate"
        K.leaves(out, p.leaf, p.leaf_d, [(CX, SY - 17, a, 14, 6.4) for a in (-64, 64)], prof)
        K.leaf(out, p.leaf_l, p.leaf, CX, SY - 19, 0, 8, 3.6, prof)
    elif k == "square-pair":
        _seg(out, p.stem, st, (CX, SY - 22), 3.2)
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 8, a, 9, 5) for a in (-70, 70)]
            + [(CX, SY - 19, a, 11, 5.6) for a in (-58, 58)],
            "ovate",
            serrate=3,
        )
    elif k == "tendril":
        _cubic(out, p.stem, st, (CX - 1, SY - 8), (CX + 2, SY - 15), (CX, SY - 21), 2)
        out.fill(p.leaf, K.lobed_d(CX - 1, SY - 17, -40, 9, 3, 0.5, 120))
        K.leaf(out, p.leaf, p.leaf_d, CX, SY - 13, 62, 10, 5)
        out.line(p.stem, f"M{CX} {SY - 21}q4-5 1-9q-3-3-6 0q-1 3 2 3", 1.1)
    elif k == "twig":
        _cubic(out, WOOD, st, (CX + 1, SY - 12), (CX + 4, SY - 22), (CX + 3, SY - 32), 2.6)
        if sp.leaf_shape == "pinnate":
            _pinnate(out, p, CX + 3, SY - 30, -20, 16, 4, 3.4)
            _pinnate(out, p, CX + 2, SY - 20, 58, 13, 3, 3.0)
        else:
            _trifol(out, p, CX + 3, SY - 31, 0, 1.0)
            _trifol(out, p, CX + 2, SY - 19, 70, 0.8)
    elif k == "trifoliate":
        _cubic(out, p.stem, st, (CX - 3, SY - 8), (CX - 8, SY - 14), (CX - 10, SY - 20), 1.4)
        _cubic(out, p.stem, st, (CX + 3, SY - 8), (CX + 7, SY - 12), (CX + 9, SY - 18), 1.4)
        _trifol(out, p, CX - 10, SY - 20, -25, 0.9)
        _trifol(out, p, CX + 9, SY - 18, 30, 0.8)


def _trifol(out, p, x, y, ang, s, dark=True):
    K.leaves(
        out,
        p.leaf,
        p.leaf_d if dark else None,
        [(x, y, ang + a, 9 * s, 4.4 * s) for a in (-54, 54)] + [(x, y, ang, 11 * s, 5 * s)],
        "ovate",
    )


def _pinnate(out, p, x, y, ang, length, pairs, lw, color=None, dark="", stem=True):
    """Compound leaf: rachis + leaflet pairs + terminal leaflet."""
    c = color or p.leaf
    cd = p.leaf_d if dark == "" else dark
    tx, ty = polar(x, y, ang, length)
    if stem:
        _seg(out, p.stem, (x, y), (tx, ty), 0.9)
    specs = []
    for i in range(pairs):
        bx, by = polar(x, y, ang, length * (0.3 + 0.7 * i / max(1, pairs)))
        specs += [(bx, by, ang + sd * 58, lw * 1.9, lw * 0.8) for sd in (-1, 1)]
    specs.append((tx, ty, ang, lw * 2.1, lw * 0.9))
    K.leaves(out, c, cd, specs, "ovate")


# --- Trees ---------------------------------------------------------------------------


def _stake(out, x, top):
    out.line(WOOD_L, f"M{x} {SY}V{top}", 1.8)


def _young_tree(sp, p, out, rng):
    """Joven: a sapling on a nursery stake. Each species keeps its habit:
    ceibo low and leaning, acacia negra tall and sparse, blanca a lollipop."""
    out.z = 0
    if sp.crown == "airy":
        _stake(out, CX + 7, SY - 70)
        out.fill(WOOD, K.taper([(CX, SY), (CX + 1, SY - 40), (CX, SY - 86)], 3.6, 1.6))
        out.line(WOOD_L, f"M{CX + 1} {SY - 30}h6M{CX + 1} {SY - 58}h6", 1.1)
        out.line(WOOD, f"M{CX} {SY - 66}l-12-8M{CX} {SY - 76}l10-8M{CX - 1} {SY - 18}l-4-2", 1.2)
        out.z = 1
        for y, half in ((SY - 76, 15), (SY - 86, 11), (SY - 66, 9)):
            lumps = [
                (CX + dx + rng(-1, 1), y + rng(-1.5, 1.5), 3.4) for dx in range(-half, half + 1, 4)
            ]
            _crown(out, p, lumps, light=False)
    elif sp.crown == "spread":
        _stake(out, CX + 9, SY - 40)
        out.fill(
            WOOD,
            K.taper(
                K.curve_pts((CX, SY), (CX - 8, SY - 14), (CX + 6, SY - 28), (CX - 6, SY - 40), 6),
                4.6,
                2,
            ),
        )
        out.fill(WOOD, K.taper([(CX - 6, SY - 38), (CX - 18, SY - 46), (CX - 26, SY - 48)], 2, 1))
        out.line(WOOD_L, f"M{CX + 2} {SY - 24}h7", 1.1)
        out.z = 1
        _crown(
            out,
            p,
            [
                (CX - 26, SY - 50, 7),
                (CX - 14, SY - 54, 8.5),
                (CX - 1, SY - 52, 8.5),
                (CX + 12, SY - 48, 7),
                (CX - 8, SY - 46, 6),
            ],
        )
    else:  # acacia blanca: a straight whip with a few light pinnate leaves
        _stake(out, CX + 7, SY - 50)
        out.fill(WOOD, K.taper([(CX, SY), (CX + 1, SY - 36), (CX - 1, SY - 72)], 3.4, 1.4))
        out.line(WOOD_L, f"M{CX + 1} {SY - 22}h6M{CX + 1} {SY - 44}h6", 1.1)
        out.z = 1
        for y, a, ln in (
            (SY - 74, 0, 18),
            (SY - 66, -55, 20),
            (SY - 58, 60, 20),
            (SY - 48, -62, 17),
            (SY - 40, 64, 15),
        ):
            _pinnate(out, p, CX, y, a, ln, 3, 3.2)
    out.z = 0


def _ceibo(sp, p, stage, out, cls, rng):
    """Twisted trunk, low umbrella crown, crests of red flowers on top."""
    tr = K.curve_pts((CX + 2, SY), (CX - 12, SY - 22), (CX + 12, SY - 38), (CX - 3, SY - 56), 8)
    out.fill(WOOD, K.taper(tr, 11, 5))
    out.fill(WOOD, K.taper([(CX - 3, SY - 52), (CX - 18, SY - 62), (CX - 34, SY - 70)], 4.6, 1.6))
    out.fill(WOOD, K.taper([(CX - 2, SY - 54), (CX + 14, SY - 64), (CX + 34, SY - 72)], 4.4, 1.6))
    out.fill(WOOD_D, K.taper(tr[2:6], 2.6, 1.6))
    out.z = 1
    crown = [
        (CX - 42, SY - 76, 9),
        (CX - 28, SY - 84, 12),
        (CX - 10, SY - 88, 12.5),
        (CX + 8, SY - 89, 12.5),
        (CX + 26, SY - 84, 12),
        (CX + 42, SY - 77, 9),
        (CX - 16, SY - 76, 9),
        (CX + 16, SY - 76, 9),
        (CX, SY - 79, 9),
    ]
    _crown(out, p, crown)
    for x, y, r in crown[:6]:  # trifoliate leaves breaking the crown edge
        _trifol(out, p, x + rng(-3, 3), y - r * 0.7, rng(-40, 40), 0.7, dark=False)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        crests = [
            (CX - 42, SY - 84),
            (CX - 28, SY - 95),
            (CX - 12, SY - 100),
            (CX + 6, SY - 101),
            (CX + 24, SY - 96),
            (CX + 40, SY - 86),
            (CX - 20, SY - 82),
            (CX + 16, SY - 84),
            (CX - 2, SY - 90),
        ]
        specs, dark = [], []
        for x, y in crests:  # a crested raceme: sickle banner petals stacked up a spike
            for i, a in enumerate((-30, 24, -14, 10)):
                (specs if i % 2 == 0 else dark).append(
                    (x + (1 if i % 2 else -1), y - i * 3.4, a, 8 - i * 1.1, 3.6)
                )
        K.leaves(heads, p.fl, None, specs, "petal")
        K.leaves(heads, p.fl_d, None, dark, "petal")
    elif stage == "fruto":
        for x, y in (
            (CX - 34, SY - 72),
            (CX - 14, SY - 74),
            (CX + 10, SY - 75),
            (CX + 30, SY - 72),
            (CX - 2, SY - 72),
        ):
            heads.fill(p.fr, f"M{K.P(x, y)}q-2 7-1 14q1 3 3 0q1-7-2-14z")
    out.group(cls, heads, z=2)


def _acacia_negra(sp, p, stage, out, cls, rng):
    """Tall straight trunk with thorns, airy tiers of fine leaflets, long
    twisted dark pods."""
    out.fill(
        WOOD, K.taper([(CX, SY), (CX + 1, SY - 40), (CX - 1, SY - 80), (CX, SY - 108)], 7, 2.4)
    )
    out.fill(
        WOOD,
        "".join(
            K.taper([(CX, y0), ((CX + x1) / 2, (y0 + y1) / 2 + 2), (x1, y1)], 3, 1.2)
            for y0, x1, y1 in (
                (SY - 64, CX - 32, SY - 88),
                (SY - 72, CX + 34, SY - 94),
                (SY - 86, CX - 22, SY - 108),
                (SY - 92, CX + 20, SY - 112),
            )
        ),
    )
    out.line(
        WOOD_D,
        f"M{CX - 3} {SY - 24}l-6-3m6-11-6-4"
        f"M{CX + 3} {SY - 30}l6-3m-6-17 6-4M{CX + 3} {SY - 12}l5-2",
        1.4,
    )
    out.z = 1
    for y, half in ((SY - 90, 36), (SY - 104, 28), (SY - 117, 18), (SY - 76, 20)):
        # a layer of fine pinnate foliage: flattened, overlapping lumps
        # (shade underneath, lit on top) frayed by leaflet strokes on top
        lumps, x = [], CX - half
        while x <= CX + half:
            e = 1 - ((x - CX) / (half + 6)) ** 2
            lumps.append((x, y + rng(-1.5, 1.5) - 2 * e, rng(5.5, 7), rng(3, 4.2)))
            x += rng(5, 7)
        out.fill(p.leaf_b, "".join(K.ellipse_d(x + 1, yy + 1.6, rx, ry) for x, yy, rx, ry in lumps))
        out.fill(
            p.leaf,
            "".join(K.ellipse_d(x - 0.6, yy - 0.6, rx * 0.85, ry * 0.8) for x, yy, rx, ry in lumps),
        )
        out.line(
            p.leaf_l,
            "".join(
                f"M{K.P(x - 2, yy - ry * 0.7)}l{K.P(rng(-2, 1), -2 - rng(0, 1.5))}"
                for x, yy, rx, ry in lumps[::2]
            ),
            1.1,
        )
    out.z = 0
    heads = Ink()
    if stage == "fruto":
        d = ""
        for x, y, ln in (
            (CX - 28, SY - 84, 22),
            (CX - 10, SY - 70, 18),
            (CX + 14, SY - 86, 24),
            (CX + 30, SY - 84, 20),
            (CX + 2, SY - 100, 16),
        ):
            d += (
                f"M{K.P(x, y)}c"
                + K.nums(
                    3,
                    ln * 0.3,
                    -3,
                    ln * 0.6,
                    1,
                    ln,
                    2,
                    1,
                    3,
                    0,
                    2,
                    -2,
                    -3,
                    -ln * 0.4,
                    3,
                    -ln * 0.7,
                    -1,
                    -ln + 1,
                )
                + "z"
            )
        heads.fill(p.fr, d)
    elif stage == "flor":  # inconspicuous greenish catkins: a fresh tint on the tiers
        heads.dots(
            mix(p.leaf, "#E6E08A", 0.65),
            [
                (CX - 20, SY - 88),
                (CX + 18, SY - 94),
                (CX - 4, SY - 114),
                (CX + 26, SY - 84),
                (CX - 30, SY - 84),
                (CX + 6, SY - 102),
                (CX - 12, SY - 104),
                (CX + 10, SY - 80),
            ],
            1.8,
        )
    out.group(cls, heads, z=2)


def _acacia_blanca(sp, p, stage, out, cls, rng):
    """Dense round crown held high, light green, hanging white racemes."""
    out.fill(WOOD, K.taper([(CX, SY), (CX - 1, SY - 28), (CX + 1, SY - 52), (CX, SY - 70)], 8, 4))
    out.fill(
        WOOD,
        K.taper([(CX, SY - 52), (CX - 12, SY - 68), (CX - 16, SY - 80)], 3.4, 1.4)
        + K.taper([(CX, SY - 54), (CX + 12, SY - 70), (CX + 15, SY - 82)], 3.4, 1.4),
    )
    out.fill(WOOD_D, K.taper([(CX - 1, SY - 6), (CX, SY - 26), (CX - 1, SY - 46)], 1.6, 1))
    out.z = 1
    cy = SY - 78
    lumps = []
    for i in range(14):
        a = i * 2.4
        r = 24 * math.sqrt((i + 0.5) / 14)
        lumps.append((CX + r * 0.74 * math.cos(a), cy + r * 1.45 * math.sin(a), 12 - i * 0.2))
    _crown(out, p, lumps)
    rim = []
    for i in range(9):
        a = i * math.tau / 9 + rng(-0.2, 0.2)
        rim.append((CX + 30 * math.cos(a), cy + 28 * math.sin(a), math.degrees(a) + 90))
    out.z = 0
    heads = Ink()
    spots = [
        (CX - 20, cy + 14),
        (CX - 8, cy + 26),
        (CX + 8, cy + 24),
        (CX + 20, cy + 10),
        (CX + 22, cy - 12),
        (CX - 22, cy - 10),
        (CX - 4, cy + 4),
        (CX + 8, cy - 22),
        (CX - 10, cy - 30),
    ]
    if stage == "flor":
        # slim pendant racemes: a green rachis with pea flowers alternating
        # down it, tapering — separate white tassels, not one pale blob
        hang = [
            (CX - 22, cy - 2),
            (CX - 11, cy + 10),
            (CX + 3, cy + 13),
            (CX + 16, cy + 7),
            (CX + 24, cy - 6),
            (CX - 6, cy - 18),
            (CX + 11, cy - 24),
        ]
        heads.line(p.leaf_d, "".join(f"M{K.P(x, y - 2)}q1 9 0 17" for x, y in hang), 0.8)
        flo = [
            (x + (1.3 if j % 2 else -1.3) * (1 - j / 9), y + j * 2.9, 1.9 - j * 0.14)
            for x, y in hang
            for j in range(6)
        ]
        for r in sorted({f[2] for f in flo}, reverse=True):
            heads.dots(p.fl_d, [(x + 0.5, y + 0.6) for x, y, rr in flo if rr == r], r)
        for r in sorted({f[2] for f in flo}, reverse=True):
            heads.dots(p.fl, [(x - 0.2, y - 0.2) for x, y, rr in flo if rr == r], r * 0.82)
    elif stage == "fruto":
        heads.fill(p.fr, "".join(f"M{K.P(x, y)}q-3 6-2 13q1 2 3 1q0-8-1-14z" for x, y in spots[:6]))
    out.group(cls, heads, z=2)


def tree(sp, p, stage, out, cls, tip, rng):
    from saphi_art.species_ar import TREE_ADULT, TREE_YOUNG

    if stage == "crecimiento":
        if sp.crown in TREE_YOUNG:
            out.z = 0
            return TREE_YOUNG[sp.crown](sp, p, out, rng)
        return _young_tree(sp, p, out, rng)
    if sp.crown in TREE_ADULT:
        return TREE_ADULT[sp.crown](sp, p, stage, out, cls, rng)
    {"spread": _ceibo, "airy": _acacia_negra}.get(sp.crown, _acacia_blanca)(
        sp, p, stage, out, cls, rng
    )


# --- Shrubs --------------------------------------------------------------------------


def _romero(sp, p, stage, out, cls, rng, sc):
    stems = [(-22, 0.72), (-12, 0.92), (-2, 1.0), (9, 0.95), (20, 0.78), (28, 0.6)]
    if sc < 1:
        stems = stems[1:5]
    heads, back, front = [], [], []
    for dx, hh in stems:
        h = 96 * sc * hh
        p0, p1 = (CX + dx * 0.12, SY), (CX + dx * 0.3, SY - h * 0.35)
        p2, p3 = (CX + dx * 0.9, SY - h * 0.7), (CX + dx, SY - h)
        out.line(WOOD, f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}", 2.2 if hh > 0.8 else 1.8)
        for i in range(4, 16):
            t = i / 16
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            back.append((x, y, a + 40, 9 - t * 3))
            front.append((x, y, a - 40, 9 - t * 3))
            if i % 6 == 1:
                heads.append((x + (3 if i % 12 == 1 else -3), y))
        front.append((p3[0], p3[1] + 1, a, 6))
    out.z = 1
    K.needles(out, p.leaf_d, back, 1.9)
    K.needles(out, p.leaf, front, 1.9)
    out.z = 0
    if stage == "flor":
        out.raw(
            f'<g class="{cls}">'
            + "".join(flower("star", p.fl, x, y, 0.8) for x, y in heads)
            + "</g>",
            z=2,
        )
    elif stage == "fruto":
        sub = Ink()
        sub.dots(p.fr, heads[::2], 1.4)
        out.group(cls, sub, z=2)


def _hortensia(sp, p, stage, out, cls, rng, sc):
    """Rounded bush of big serrated leaves; mophead domes nestle into it."""
    specs = []
    n = 12 if sc == 1 else 8
    for i in range(n):
        a = -80 + 160 * i / (n - 1) + rng(-6, 6)
        r = rng(0.45, 1.0)
        bx = CX + math.sin(math.radians(a)) * 14 * r * sc
        by = SY - 6 - 34 * sc * r * abs(math.cos(math.radians(a)))
        specs.append((bx, by, a * 1.05, 26 * (0.7 + sc * 0.3), 10.5))
    out.line(p.stem, "".join(f"M{CX} {SY}L{K.P(x, y)}" for x, y, *_ in specs[::2]), 2)
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate", serrate=2)
    if stage == "crecimiento":
        return
    heads = Ink()
    c, cd, cl = (
        (p.fl, p.fl_d, p.fl_l) if stage == "flor" else (p.fr, shade(p.fr, 0.25), tint(p.fr, 0.35))
    )
    domes = [(CX - 19, SY - 60, 13), (CX + 18, SY - 58, 12.5), (CX, SY - 74, 14)]
    K.blob(heads, cd, domes)
    K.blob(heads, c, [(x - r * 0.12, y - r * 0.14, r * 0.86) for x, y, r in domes])
    flo = []
    for x, y, r in domes:  # four-petal florets: light crosses on the dome
        for j in range(8):
            a = j * 2.4
            rr = r * 0.66 * math.sqrt((j + 0.5) / 8)
            flo.append((x - 1 + rr * math.cos(a), y - 1 + rr * math.sin(a)))
    heads.line(cl, "".join(f"M{K.P(x - 1.6, y)}h3.2M{K.P(x, y - 1.6)}v3.2" for x, y in flo), 1.5)
    out.group(cls, heads, z=2)
    # front leaves tuck under the domes so they sit in the foliage
    front = [
        (CX - 8, SY - 30, -48, 24, 10),
        (CX + 8, SY - 30, 50, 24, 10),
        (CX, SY - 40, -6, 20, 9),
    ]
    out.z = 3
    K.leaves(out, p.leaf, p.leaf_d, front, "ovate", serrate=2)
    out.z = 0


def _azalea(sp, p, stage, out, cls, rng, sc):
    h = 74 * sc
    out.line(
        WOOD,
        "".join(
            f"M{CX + dx * 0.2} {SY}q{K.nums(dx * 0.4, -12, dx, -h * 0.5)}"
            for dx in (-16, -5, 7, 17)
        ),
        2.2,
    )
    mound = [
        (CX - 22, SY - h * 0.38, 12),
        (CX + 22, SY - h * 0.38, 12),
        (CX - 10, SY - h * 0.64, 15),
        (CX + 10, SY - h * 0.66, 15),
        (CX, SY - h * 0.4, 14),
        (CX - 30, SY - h * 0.2, 7),
        (CX + 30, SY - h * 0.2, 7),
    ]
    mound = [(x, y, r * (0.65 + sc * 0.35)) for x, y, r in mound]
    out.z = 1
    _crown(out, p, mound, light=False)
    specs = []
    for x, y, r in mound[:5]:
        for _ in range(3):
            a = rng(-150, 150)
            specs.append((*polar(x, y, a, r * 0.55), a, 9, 4))
    K.leaves(out, p.leaf_l, None, specs, "ovate")
    out.z = 0
    heads = Ink()
    spots = [
        (CX - 24, SY - h * 0.5),
        (CX - 11, SY - h * 0.82),
        (CX + 8, SY - h * 0.86),
        (CX + 24, SY - h * 0.56),
        (CX - 2, SY - h * 0.58),
        (CX + 13, SY - h * 0.38),
        (CX - 15, SY - h * 0.33),
        (CX + 30, SY - h * 0.3),
        (CX - 30, SY - h * 0.28),
    ]
    if stage == "flor":
        for x, y in spots:
            _star(heads, p.fl, p.fl_d, x, y, 6.6, ang=rng(0, 70), inner=0.72)
        heads.dots(p.fl_l, spots, 1.3)
    elif stage == "fruto":
        heads.fill(p.fr, "".join(K.ellipse_d(x, y, 1.6, 2.6) for x, y in spots[::2]))
    out.group(cls, heads, z=2)


def shrub(sp, p, stage, out, cls, tip, rng):
    sc = 0.62 if stage == "crecimiento" else 1.0
    if sp.flower_shape == "mophead":
        return _hortensia(sp, p, stage, out, cls, rng, sc)
    if sp.flower_shape == "cup":
        return _azalea(sp, p, stage, out, cls, rng, sc)
    return _romero(sp, p, stage, out, cls, rng, sc)


# --- Perennials ------------------------------------------------------------------------


def _frutilla(sp, p, stage, out, cls, tip, rng):
    subs = _tips(tip) or [out, out, out]
    sc = 0.78 if stage == "crecimiento" else 1.0
    angs = (-64, -40, -16, 10, 34, 58) if sc == 1 else (-50, -18, 16, 48)
    for i, a in enumerate(angs):
        ln = (30 + 5 * (i % 2)) * sc
        x, y = polar(CX, SY - 2, a * 0.85, ln)
        sub = subs[i % 3]
        _seg(sub, p.stem, (CX, SY - 1), (x, y), 1.4)
        _trifol(sub, p, x, y, a, 1.3 * sc)
    _flush_tips(out, tip, subs)
    heads = Ink()
    if stage == "flor":
        for x, y in ((CX - 18, SY - 40), (CX + 17, SY - 42), (CX + 2, SY - 50)):
            _seg(out, p.stem, (CX, SY - 4), (x, y), 1.2)
            _star(heads, p.fl, mix(p.fl, "#C9C0A8", 0.55), x, y, 5.4, inner=0.8)
        heads.dots("#E8C43E", [(CX - 18, SY - 40), (CX + 17, SY - 42), (CX + 2, SY - 50)], 1.7)
    elif stage == "fruto":
        berries = ((CX - 26, SY - 13), (CX + 24, SY - 15), (CX - 8, SY - 11))
        out.line(
            p.stem,
            "".join(f"M{CX} {SY - 4}Q{K.P(x, SY - 26)} {K.P(x, y - 6)}" for x, y in berries),
            1.2,
        )
        for x, y in berries:
            heads.fill(
                p.fr,
                f"M{K.P(x - 5, y - 5)}c" + K.nums(-1, 7, 3, 12, 5, 13, 2, -1, 6, -6, 5, -13) + "z",
            )
            heads.fill(
                p.fr_d,
                f"M{K.P(x + 1, y - 5)}c" + K.nums(3, 5, 1, 11, -1, 13, 2, -1, 6, -6, 4, -13) + "z",
            )
            _calyx(heads, p.leaf, x, y - 5.5, 4.4)
        heads.dots(
            "#F3E3A6",
            [
                (x + dx, y + dy)
                for x, y in berries
                for dx, dy in ((-2.4, -1), (0, 1.5), (2.2, -1.4), (-0.8, 4.4))
            ],
            0.5,
        )
        out.line(p.stem, f"M{CX} {SY - 3}q20 2 40 0", 1.1)
        K.leaf(out, p.leaf, p.leaf_d, CX + 40, SY - 3, 0, 7, 3.4)
    out.group(cls, heads, z=2)


def _salvia_mex(sp, p, stage, out, cls, tip, rng):
    sc = 0.6 if stage == "crecimiento" else 1.0
    heads = Ink()
    stems = ((-30, -12, 0.78), (-16, -5, 0.95), (-2, 1, 1.0), (12, 6, 0.95), (25, 11, 0.8))
    if sc < 1:
        stems = ((-16, -8, 0.9), (-3, -2, 1.0), (10, 4, 0.92))
    specs, dots, dark, white = [], [], [], []
    for dx, lean, hh in stems:
        h = 98 * sc * hh
        p0, p1, p2, p3 = (
            (CX, SY),
            (CX + dx * 0.4, SY - h * 0.4),
            (CX + dx, SY - h * 0.7),
            (CX + dx + lean, SY - h),
        )
        out.line(p.stem, f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}", 1.9)
        for t in (0.22, 0.42, 0.62):
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            specs += [(x, y, a - 58, 19 - t * 9, 3.8), (x, y, a + 58, 19 - t * 9, 3.8)]
        if stage in ("flor", "fruto"):  # velvety calyces along an arching wand
            side = 1 if dx >= 0 else -1
            q0, q1 = p3, (p3[0] + lean * 0.4, p3[1] - 14)
            q3 = (p3[0] + lean * 0.6 + side * 3, p3[1] - 28)
            q2 = (q3[0] - side * 3, q3[1] + 6)
            heads.line(p.stem, f"M{K.P(*q0)}C{K.P(*q1)} {K.P(*q2)} {K.P(*q3)}", 1.1)
            for i in range(9):
                t = 0.1 + 0.9 * i / 8
                x, y = K.bez(q0, q1, q2, q3, t)
                a = K.bez_tangent(q0, q1, q2, q3, t)
                dots.append((x, y))
                dark.append((x + 0.8, y + 0.6))
                if i % 2 == 0 and i < 8:
                    white.append(polar(x, y, a + (90 if i % 4 else -90), 3.6))
    K.leaves(out, p.leaf, p.leaf_d, specs, "lanceolate")
    if dots:
        c = p.fl if stage == "flor" else p.fr
        heads.dots(shade(c, 0.3), dark, 2.3)
        heads.dots(c, dots, 2)
        if stage == "flor":
            heads.dots("#F4F0F6", white, 1.1)
    out.group(cls, heads, z=2)


def perennial(sp, p, stage, out, cls, tip, rng):
    if sp.habit == "rosette":
        return _frutilla(sp, p, stage, out, cls, tip, rng)
    return _salvia_mex(sp, p, stage, out, cls, tip, rng)


# --- Climbers ----------------------------------------------------------------------------


def _mburucuya(sp, p, stage, out, cls, rng):
    """Passionflower on a light trellis: palmate leaves, tendrils, corona
    flowers and orange egg fruit."""
    young = stage == "crecimiento"
    th = 72 if young else 104
    lat = f"M{CX - 24} {SY}V{SY - th}M{CX + 24} {SY}V{SY - th}"
    for k in range(0, th - 20, 26):
        lat += f"M{CX - 24} {SY - 8 - k}l48-24m0 24-48-24"
    out.line(mix(WOOD_L, "#FFFFFF", 0.35), lat, 1.4)
    segs = [
        ((CX, SY), (CX - 22, SY - 20), (CX + 22, SY - 36), (CX - 2, SY - 54)),
        ((CX - 2, SY - 54), (CX - 24, SY - 68), (CX + 22, SY - 84), (CX - 4, SY - 104)),
    ]
    if young:
        segs = [((CX, SY), (CX - 20, SY - 18), (CX + 22, SY - 40), (CX - 2, SY - 68))]
    nodes = []
    for seg in segs:
        out.line(p.stem, f"M{K.P(*seg[0])}C{K.P(*seg[1])} {K.P(*seg[2])} {K.P(*seg[3])}", 1.8)
        for t in (0.2, 0.52, 0.85):
            nodes.append((*K.bez(*seg, t), K.bez_tangent(*seg, t)))
    tend = ""
    out.z = 1
    for i, (x, y, a) in enumerate(nodes):
        side = 1 if i % 2 else -1
        la = a + side * 75
        lx, ly = polar(x, y, la, 7)
        out.fill(p.leaf, K.lobed_d(lx, ly, la, 12, 5, 0.36, 200))
        out.fill(p.leaf_d, K.lobed_d(lx, ly, la, 12, 5, 0.36, 200, half=True))
        if i % 2 == 0:
            tx, ty = polar(x, y, a - side * 70, 8)
            tend += (
                f"M{K.P(x, y)}L{K.P(tx, ty)}q"
                + K.nums(side * 4, -2, side * 2, -6)
                + "q"
                + K.nums(-2, -2, -side * 3, 0)
            )
    out.line(p.stem, tend, 0.9)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        fl = ((CX + 18, SY - 44), (CX - 18, SY - 74), (CX + 12, SY - 100))
        for x, y in fl:
            _star(heads, "#F1EEF6", "#CFC8DE", x, y, 10, ang=rng(0, 36), inner=0.7, n=10)
        heads.dots(p.fl, fl, 6.8)
        heads.dots("#F1EEF6", fl, 4.6)
        heads.dots(shade(p.fl, 0.55), fl, 3.4)
        heads.dots("#9DBF5E", fl, 1.9)
    elif stage == "fruto":
        fr = ((CX + 16, SY - 44), (CX - 16, SY - 72), (CX + 8, SY - 98), (CX - 20, SY - 38))
        heads.line(p.stem, "".join(f"M{K.P(x, y - 9)}v3" for x, y in fr), 0.9)
        heads.fill(p.fr_d, "".join(K.ellipse_d(x, y, 5.6, 6.8) for x, y in fr))
        heads.fill(p.fr, "".join(K.ellipse_d(x - 0.8, y - 1, 4.6, 5.8) for x, y in fr))
        heads.dots(p.fr_l, [(x - 2, y - 3) for x, y in fr], 1.3)
    out.group(cls, heads, z=2)


def _chaucha(sp, p, stage, out, cls, rng):
    """Bean twining up a cane pole: trifoliate leaves, white pea flowers,
    hanging green pods."""
    young = stage == "crecimiento"
    ph = 76 if young else 114
    out.line(WOOD_L, f"M{CX + 1} {SY}V{SY - ph}", 3)
    turns = 3 if young else 5
    h = ph - 6
    d = f"M{CX} {SY}"
    for i in range(turns):
        y1 = SY - h * (i + 0.5) / turns
        y2 = SY - h * (i + 1) / turns
        y0 = SY - h * i / turns
        d += f"Q{CX - 9} {K.num((y0 + y1) / 2)} {CX + 1} {K.num(y1)}"
        d += f"Q{CX + 10} {K.num((y1 + y2) / 2)} {CX + 1} {K.num(y2)}"
    out.line(p.stem, d, 1.8)
    out.z = 1
    for i in range(turns * 2):
        y = SY - 14 - h * i / (turns * 2) * 0.95
        side = -1 if i % 2 else 1
        x = CX + side * 8
        _seg(out, p.stem, (CX + 1, y), (x, y - 4), 1)
        _trifol(out, p, x, y - 4, side * 55, 1.25)
    out.z = 0
    heads = Ink()
    spots = (
        (CX - 9, SY - 40),
        (CX + 11, SY - 58),
        (CX - 10, SY - 78),
        (CX + 10, SY - 96),
        (CX - 8, SY - 24),
    )
    if stage == "flor":
        K.leaves(
            heads,
            p.fl,
            mix(p.fl, "#AEB99C", 0.7),
            [(x, y, 25 if i % 2 else -25, 7, 5) for i, (x, y) in enumerate(spots)],
            "round",
        )
        heads.dots(mix(p.fl, "#9DB07E", 0.5), [(x, y + 1) for x, y in spots], 1.6)
    elif stage == "fruto":
        K.leaves(
            heads,
            p.fr,
            p.fr_d,
            [
                (x, y, 180 + a, 24, 2.8)
                for x, y, a in (
                    (CX - 18, SY - 34, 8),
                    (CX - 13, SY - 32, -6),
                    (CX + 17, SY - 56, -8),
                    (CX + 22, SY - 54, 6),
                    (CX - 18, SY - 78, 6),
                    (CX + 17, SY - 94, -4),
                )
            ],
            "strap",
            bend=0.08,
        )
    out.group(cls, heads, z=2)


def climber(sp, p, stage, out, cls, tip, rng):
    if sp.leaf_shape == "lobed":
        return _mburucuya(sp, p, stage, out, cls, rng)
    return _chaucha(sp, p, stage, out, cls, rng)


# --- Grass / bulbs ------------------------------------------------------------------------


def grass(sp, p, stage, out, cls, tip, rng):
    sc = 0.66 if stage == "crecimiento" else 1.0
    subs = _tips(tip) or [out, out, out]
    out.fill(p.leaf_d, K.ellipse_d(CX, SY - 3, 10 * sc + 2, 4))
    n = 26 if sc == 1 else 16
    for back in (True, False):
        for i in range(n):
            if (i % 2 == 0) != back:
                continue
            a = (i - (n - 1) / 2) / ((n - 1) / 2)  # -1..1
            ln = (80 - abs(a) * 22) * sc * rng(0.85, 1.05)
            ex, ey = a * 44 * sc, -ln + abs(a) ** 2 * 34 * sc
            subs[i % 3].line(
                p.leaf_d if back else p.leaf,
                f"M{K.P(CX + a * 6, SY - 2)}q{K.nums(a * 10 * sc, -ln * 0.95, ex - a * 6, ey)}",
                1.3,
            )
    _flush_tips(out, tip, subs)
    if stage in ("flor", "fruto"):
        heads = Ink()
        c = p.fl if stage == "flor" else p.fr
        stalks, awns, awns2 = "", "", ""
        for i in range(9):
            a = (i - 4) / 4
            bx, by = CX + a * 34, SY - 106 + abs(a) ** 2 * 30
            stalks += f"M{K.P(CX + a * 3, SY - 30)}Q{K.P(CX + a * 10, SY - 90)} {K.P(bx, by)}"
            for j in range(5):  # hair-fine awns streaming downwind
                seg = f"M{K.P(bx - a * 0.8 * j, by + j * 3)}q"
                seg += K.nums(5 + j, 4 + j, 11 + j, 5 + j * 1.5)
                if (i + j) % 2:
                    awns += seg
                else:
                    awns2 += seg
        heads.line(c, stalks, 1)
        heads.line(c, awns, 0.9)
        heads.line(tint(c, 0.5), awns2, 0.9)
        out.group(cls, heads, z=2)


def bulb_strap(sp, p, stage, out, cls, tip, rng):
    subs = _tips(tip) or [out, out, out]
    heads = Ink()
    sc = 0.65 if stage == "crecimiento" else 1.0
    if sp.root_type == "bulb":  # onion: upright hollow blue-green quills
        for i in range(7):
            a = (i - 3) * 8 + rng(-3, 3)
            ln = (60 - abs(i - 3) * 5) * sc
            bend = 0.04 * (1 if a > 0 else -1)
            if stage == "fruto" and i % 2 == 0:  # harvest: tops flop over
                a, ln, bend = (i - 3) * 20, ln * 0.7, 0.32 * (1 if i > 3 else -1)
            K.leaf(
                subs[i % 3],
                p.leaf,
                p.leaf_d,
                CX + (i - 3) * 1.4,
                SY - 2,
                a,
                ln,
                3.2,
                "strap",
                bend=bend,
            )
        _flush_tips(out, tip, subs)
        if stage == "flor":
            _cubic(out, p.leaf_d, (CX, SY), (CX + 1, SY - 50), (CX - 1, SY - 80), (CX, SY - 102), 2)
            ball = []
            for j in range(26):
                a = j * 2.4
                r = 10 * math.sqrt((j + 0.5) / 26)
                ball.append((CX + r * math.cos(a), SY - 110 + r * math.sin(a)))
            heads.dots(shade(p.fl, 0.25), [(CX + 1, SY - 109)], 10.5)
            heads.dots(p.fl, ball, 2)
            heads.dots(mix(p.fl, "#8E7BA8", 0.55), ball[::3], 0.9)
        elif stage == "fruto":
            out.fill(
                p.fr,
                f"M{CX - 15} {SY + 1}c"
                + K.nums(-1, -13, 11, -15, 15, -21, 4, 6, 16, 8, 15, 21)
                + "z",
            )
            out.fill(
                p.fr_d,
                f"M{CX} {SY - 20}c"
                + K.nums(4, 6, 16, 8, 15, 21)
                + "h-11c"
                + K.nums(2, -9, -2, -15, -4, -21)
                + "z",
            )
            out.line(p.fr_l, f"M{CX - 8} {SY - 2}q1-8 7-14", 0.9)
        out.group(cls, heads, z=2)
        return
    # agapanthus: arching strap fountain over a dense clump
    sc = 0.78 if stage == "crecimiento" else 1.0
    for i in range(11):
        a = (i - 5) * 13 + rng(-4, 4)
        ln = (52 - abs(i - 5) * 2.4) * sc * rng(0.9, 1.05)
        bend = 0.09 * (1 if a > 0 else -1) * (abs(a) / 40 + 0.3)
        c, cd = (p.leaf, p.leaf_d) if i % 2 else (p.leaf_b, None)
        K.leaf(subs[i % 3], c, cd, CX, SY - 2, a, ln, 4.8, "strap", bend=bend)
    _flush_tips(out, tip, subs)
    if stage in ("flor", "fruto"):
        top = SY - 110
        _cubic(out, p.stem, (CX, SY - 4), (CX + 1, SY - 50), (CX - 2, SY - 80), (CX, top + 10), 2.2)
        cx, cy = CX, top + 6
        spokes, petals, caps = "", [], []
        for j in range(13):
            a = -160 + j * (320 / 12) + rng(-5, 5)
            r = 13 if abs(a) < 120 else 10
            ex, ey = polar(cx, cy, a, r)
            spokes += f"M{K.P(cx, cy)}l{K.P(ex - cx, ey - cy)}"
            petals.append((ex, ey, a, 8, 2.8))
            caps.append((ex, ey))
        heads.line(p.stem, spokes, 0.7)
        if stage == "flor":
            K.leaves(heads, p.fl, p.fl_d, petals, "petal")
        else:
            heads.dots(p.fr_d, caps, 2.3)
            heads.dots(p.fr, [(x - 0.4, y - 0.4) for x, y in caps], 1.8)
    out.group(cls, heads, z=2)


# --- Vegetables ------------------------------------------------------------------------------


def veg_leaf(sp, p, stage, out, cls, tip, rng):
    """Lettuce: layered ruffled rosette, pale heart; bolts at flor."""
    subs = _tips(tip) or [out, out, out]
    sc = {"crecimiento": 0.72, "flor": 0.92, "fruto": 1.12}[stage]
    rings = (
        (50, 26, 14, p.leaf_d, None),
        (32, 24, 13.5, p.leaf, p.leaf_d),
        (14, 19, 12, tint(p.leaf, 0.14), p.leaf),
        (0, 14, 10, tint(p.leaf, 0.34), None),
    )
    i = 0
    for spread, ln, w, c, cd in rings:
        angs = (-spread, -spread / 3, spread / 3, spread) if spread > 30 else (-spread, spread)
        if spread == 0:
            angs = (-8, 8)
        for a in angs:
            K.leaf(
                subs[i % 3], c, cd, CX + a * 0.12, SY - 3, a, ln * sc, w * sc, "round", serrate=3
            )
            i += 1
    _flush_tips(out, tip, subs)
    if stage == "flor":  # bolting: a tall leafy stalk with small yellow heads
        _cubic(out, p.stem, (CX, SY - 8), (CX + 1, SY - 40), (CX - 2, SY - 70), (CX, SY - 96), 2.2)
        K.leaves(
            out,
            p.leaf,
            p.leaf_d,
            [(CX, SY - 44, -50, 12, 4), (CX, SY - 60, 52, 11, 3.6), (CX, SY - 76, -48, 9, 3)],
            "lanceolate",
        )
        heads = Ink()
        fl = (
            (CX, SY - 100),
            (CX - 8, SY - 92),
            (CX + 8, SY - 90),
            (CX - 4, SY - 84),
            (CX + 5, SY - 106),
        )
        heads.line(p.stem, "".join(f"M{CX} {SY - 80}L{K.P(x, y)}" for x, y in fl), 0.8)
        for x, y in fl:
            _star(heads, p.fl, p.fl_d, x, y, 3.4, inner=0.5, n=7)
        out.group(cls, heads, z=2)


def veg_root(sp, p, stage, out, cls, tip, rng):
    """Carrot: a feathery frond fountain; orange shoulder at harvest."""
    subs = _tips(tip) or [out, out, out]
    sc = 1.7 if stage == "crecimiento" else 2.4
    for i in range(9):
        a = (i - 4) * 14 + rng(-4, 4)
        subs[i % 3].raw(
            leaf(sp.leaf_shape, p.leaf if i % 2 else p.leaf_d, CX, SY - 2, a, sc * rng(0.88, 1.05)),
            native=True,
        )
    _flush_tips(out, tip, subs)
    heads = Ink()
    if stage == "flor":  # white lacy umbel on a tall stalk
        top = SY - 96
        _cubic(out, p.stem, (CX, SY - 4), (CX - 2, SY - 40), (CX + 2, SY - 70), (CX, top + 8), 1.8)
        tips_ = [polar(CX, top + 8, -60 + j * 20, 15) for j in range(7)]
        heads.line(p.stem, "".join(f"M{CX} {top + 8}L{K.P(x, y)}" for x, y in tips_), 0.7)
        flo = [(x + (k - 0.5) * 2.4, y - 0.6) for x, y in tips_ for k in range(2)] + [(CX, top + 1)]
        heads.dots(mix(p.fl, "#A9A390", 0.6), [(x + 0.5, y + 0.5) for x, y in flo], 1.6)
        heads.dots(p.fl, flo, 1.3)
        heads.dots("#7A3E5A", [(CX, top - 1)], 1.3)  # the dark center floret
    elif stage == "fruto":
        out.fill(
            p.fr, f"M{CX - 9} {SY + 2}c" + K.nums(-1, -8, 3, -12, 9, -12, 6, 0, 10, 4, 9, 12) + "z"
        )
        out.fill(p.fr_d, f"M{CX + 2} {SY - 10}c" + K.nums(4, 1, 8, 4, 7, 12) + "h-6z")
        out.line(p.fr_l, f"M{CX - 6} {SY - 3}h3M{CX - 4} {SY - 7}h2", 0.8)
    out.group(cls, heads, z=2)


def veg_vine(sp, p, stage, out, cls, tip, rng):
    """Tomato tied to a stake; compound leaves; flower and fruit trusses."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    h = 108 * sc
    sx = CX + 15
    out.fill(WOOD_L, f"M{sx - 1.6} {SY}V{K.num(SY - h - 10)}l1.6-2 1.6 2V{SY}z")
    pts = [
        (CX, SY),
        (CX + 3, SY - h * 0.25),
        (CX - 2, SY - h * 0.5),
        (CX + 4, SY - h * 0.75),
        (CX + 1, SY - h),
    ]
    out.fill(p.stem, K.taper(pts, 3.6, 1.6))
    out.line(
        mix(WOOD_L, "#F3E8C8", 0.6),
        "".join(f"M{K.P(x, y)}L{sx} {K.num(y - 2)}" for x, y in pts[1:4]),
        1.3,
    )
    nodes = [
        (0.1, -1),
        (0.24, 1),
        (0.38, -1),
        (0.52, 1),
        (0.66, -1),
        (0.8, 1),
        (0.93, -1),
        (0.99, 1),
    ]
    if sc < 1:
        nodes = nodes[:6]
    out.z = 1
    for t, side in nodes:
        i = min(3, int(t * 4))
        f = t * 4 - i
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
        s = 1.25 - t * 0.35
        _pinnate(out, p, x, y, side * (72 - t * 34), 18 * s, 2, 3.8 * s)
    out.z = 0
    heads = Ink()
    trusses = [(CX - 15, SY - h * 0.42), (CX + 26, SY - h * 0.58), (CX - 13, SY - h * 0.76)]
    if stage == "flor":
        heads.line(
            p.stem,
            "".join(
                f"M{K.P(x + 6, y - 6)}q-6 0-8 10" for x, y in trusses + [(CX + 12, SY - h * 0.92)]
            ),
            0.9,
        )
        for x, y in trusses + [(CX + 12, SY - h * 0.92)]:
            for dx, dy in ((-3, 2), (1, 6), (-1, 10)):
                _star(heads, p.fl, None, x + dx, y + dy, 3.8, ang=dx * 10, inner=0.38)
    elif stage == "fruto":
        heads.line(p.stem, "".join(f"M{K.P(x + 7, y - 7)}q-7 1-8 9" for x, y in trusses), 1)
        balls = [
            (x + dx, y + dy, r)
            for x, y in trusses
            for dx, dy, r in ((-3, 3, 5.6), (5, 6, 5), (-1, 12.5, 4.8))
        ]
        for r in (5.6, 5, 4.8):
            heads.dots(p.fr_d, [(x, y) for x, y, rr in balls if rr == r], r)
        for r in (5.6, 5, 4.8):
            heads.dots(
                p.fr, [(x - rr * 0.14, y - rr * 0.16) for x, y, rr in balls if rr == r], r * 0.84
            )
        heads.dots(p.fr_l, [(x - r * 0.4, y - r * 0.42) for x, y, r in balls], 1.2)
        for x, y, r in balls:
            _calyx(heads, p.leaf_d, x, y - r + 0.6, 3)
    out.group(cls, heads, z=2)


def _morron(sp, p, stage, out, cls, rng):
    """Pepper: compact upright bush forking low, glossy leaves, nodding
    white flowers, blocky fruit hanging under the leaves."""
    sc = 0.6 if stage == "crecimiento" else 1.0
    h = 84 * sc
    fork = (CX, SY - h * 0.32)
    out.fill(p.stem, K.taper([(CX, SY), fork], 4, 3))
    specs = []
    for tx in (-18, -6, 7, 18):
        p0, p3 = fork, (CX + tx * sc, SY - h * (1 - abs(tx) * 0.008))
        p1, p2 = (CX + tx * 0.2, fork[1] - 10), (p3[0], p3[1] + 14)
        out.line(p.stem, f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}", 2.2)
        for t in (0.5, 1.0):
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            s = 1.25 - t * 0.3
            specs += [(x, y, a - 52, 17 * s, 7 * s), (x, y, a + 52, 15 * s, 6.4 * s)]
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    out.z = 0
    heads = Ink()
    spots = [(CX - 14, SY - h * 0.5), (CX + 15, SY - h * 0.48), (CX + 1, SY - h * 0.62)]
    if stage == "flor":
        heads.line(p.stem, "".join(f"M{K.P(x, y - 6)}q2 2 0 5" for x, y in spots), 0.9)
        for x, y in spots:
            _star(heads, p.fl, mix(p.fl, "#A3AE90", 0.7), x, y + 3, 4.8, ang=180, inner=0.6)
        heads.dots("#E8C43E", [(x, y + 3) for x, y in spots], 1.2)
    elif stage == "fruto":
        heads.line(p.leaf_d, "".join(f"M{K.P(x, y - 8)}q1 2 0 4" for x, y in spots), 1.8)
        for x, y in spots:
            heads.fill(
                p.fr,
                f"M{K.P(x - 7, y - 4)}c"
                + K.nums(-1, 10, 2, 15, 5, 13)
                + "q2 3 4 0c"
                + K.nums(3, 2, 6, -3, 5, -13)
                + "q-7-3-14 0z",
            )
            heads.fill(
                p.fr_d,
                f"M{K.P(x + 2, y - 6)}c"
                + K.nums(4, 4, 3, 14, 0, 15)
                + "c"
                + K.nums(3, 2, 6, -3, 5, -13)
                + "z",
            )
            _calyx(heads, p.leaf_d, x, y - 4.5, 4)
        heads.fill(p.fr_l, "".join(K.ellipse_d(x - 4, y, 1.1, 3) for x, y in spots))
    out.group(cls, heads, z=2)


def _zapallito(sp, p, stage, out, cls, rng):
    """Squash: big palmate leaves on long stalks fanned low and wide, big
    yellow flowers, round striped fruit resting on the soil."""
    young = stage == "crecimiento"
    lv = [
        (-64, 36, 16),
        (-34, 44, 17),
        (-4, 46, 18),
        (26, 44, 17),
        (58, 36, 16),
        (-16, 26, 13),
        (12, 26, 13),
    ]
    if young:
        lv = [(-60, 26, 12), (-26, 30, 13), (8, 32, 13), (44, 26, 12)]
    stalks = ""
    out.z = 1
    for a, ln, r in lv:
        x, y = polar(CX, SY - 2, a, ln)
        stalks += f"M{CX} {SY - 2}Q{K.P(*polar(CX, SY - 2, a * 0.5, ln * 0.6))} {K.P(x, y)}"
        la = a * 0.6
        out.fill(p.leaf, K.lobed_d(x, y, la, r, 5, 0.62, 260))
        out.fill(p.leaf_d, K.lobed_d(x, y, la, r, 5, 0.62, 260, half=True))
    out.line(p.stem, stalks, 2, z=0)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        fl = ((CX - 22, SY - 50), (CX + 24, SY - 46), (CX + 2, SY - 62))
        for x, y in fl:
            _star(heads, p.fl, p.fl_d, x, y, 10.5, ang=8, inner=0.6)
        heads.dots(mix(p.fl, "#C46A10", 0.5), fl, 2.6)
    elif stage == "fruto":
        for x, r in ((CX - 24, 10), (CX + 23, 9)):
            y = SY - r + 1
            _ball(heads, p.fr, p.fr_d, p.fr_l, x, y, r)
            heads.line(
                tint(p.fr, 0.32),
                f"M{K.P(x - r * 0.5, y - r * 0.6)}q{K.nums(-r * 0.2, r * 0.6, r * 0.1, r * 1.3)}"
                f"M{K.P(x, y - r * 0.85)}v{K.num(r * 1.7)}",
                1,
            )
            heads.dots(mix(p.fr, "#C9B87A", 0.5), [(x, y - r + 0.5)], 1.6)
    out.group(cls, heads, z=2)


def veg_bush(sp, p, stage, out, cls, tip, rng):
    if sp.habit == "creeping":
        return _zapallito(sp, p, stage, out, cls, rng)
    return _morron(sp, p, stage, out, cls, rng)


# --- Aromatics -----------------------------------------------------------------------------


def _lavanda(sp, p, stage, out, cls, rng):
    sc = 0.7 if stage == "crecimiento" else 1.0
    heads = Ink()
    if stage != "crecimiento":  # flower stalks rise from inside the mound
        n = 13
        c, cd = (p.fl, p.fl_d) if stage == "flor" else (p.fr, shade(p.fr, 0.25))
        stalks, spikes, flo = "", [], []
        for i in range(n):
            a = (i - (n - 1) / 2) / ((n - 1) / 2)
            hh = 114 - abs(a) ** 2 * 24 + rng(-4, 4)
            x1, y1 = CX + a * 30, SY - hh
            stalks += (
                f"M{K.P(CX + a * 5, SY - 12)}Q{K.P(CX + a * 9, SY - hh * 0.6)} {K.P(x1, y1 + 22)}"
            )
            ang = a * 16
            spikes.append((x1 - a * 2, y1 + 22, ang, 24, 3.4))
            flo += [polar(x1 - a * 2, y1 + 22, ang, 5 + j * 5) for j in range(4)]
        out.line(p.stem, stalks, 1.1)
        K.leaves(heads, c, cd, spikes, "spike")
        heads.dots(tint(c, 0.35) if stage == "flor" else shade(c, 0.2), flo, 0.9)
    if stage == "crecimiento":  # young leafy shoots, no flower stalks yet
        out.line(
            p.leaf_d,
            "".join(
                f"M{K.P(CX + d * 0.2, SY - 10)}l{K.P(d * 0.5, -40 + abs(d) * 0.5)}"
                for d in (-24, -12, 0, 12, 24)
            ),
            1.4,
        )
    back, front = [], []
    m = 19 if sc == 1 else 15
    for i in range(m):
        a = (i - (m - 1) / 2) / ((m - 1) / 2) * 80
        ln = (40 - abs(a) * 0.17) * sc * rng(0.85, 1.1)
        (back if i % 2 else front).append((CX + a * 0.06, SY - 2, a, ln))
    out.z = 1
    K.needles(out, p.leaf_b, back, 3.2)
    K.needles(out, p.leaf, front, 3)
    K.needles(out, p.leaf_l, [(CX + a * 0.1, SY - 4, a, 26 * sc) for a in (-34, -12, 10, 32)], 2.2)
    out.z = 0
    out.group(cls, heads, z=2)


def _menta(sp, p, stage, out, cls, rng):
    sc = 0.7 if stage == "crecimiento" else 1.0
    heads = Ink()
    shoots = [(-32, 0.62), (-17, 0.88), (-2, 1.0), (13, 0.92), (28, 0.7)]
    if sc < 1:
        shoots = [(-26, 0.6), (-9, 0.85), (9, 0.75), (26, 0.55)]
    out.line(
        p.stem,
        f"M{CX + shoots[0][0] - 8} {SY - 1}Q{CX} {SY - 5} {CX + shoots[-1][0] + 8} {SY - 1}",
        1.8,
    )
    specs, tops, flo, dark = [], [], [], []
    for dx, up in shoots:
        h = 76 * up * sc
        x0, y0 = CX + dx, SY - 3
        x1, y1 = x0 + dx * 0.12, SY - h
        _seg(out, p.stem, (x0, y0), (x1, y1), 2.6)
        for j in range(3):
            t = 0.3 + j * 0.27
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            s = 1.15 - t * 0.5
            specs += [(x, y, -70 + j * 8, 14 * s, 7 * s), (x, y, 70 - j * 8, 14 * s, 7 * s)]
        tops.append((x1, y1 + 1, 0, 8 * sc, 3.8))
        if stage in ("flor", "fruto"):
            for j in range(4):
                yy = y1 - 3 - j * 4
                flo += [(x1 - 1.6, yy), (x1 + 1.6, yy)]
                dark.append((x1 + 1.6, yy + 0.8))
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate", serrate=2)
    K.leaves(out, p.leaf_l, None, tops, "ovate")
    if flo:
        c = p.fl if stage == "flor" else p.fr
        heads.dots(c, flo, 2.2)
        heads.dots(shade(c, 0.25), dark, 1.2)
    out.group(cls, heads, z=2)


def _hinojo(sp, p, stage, out, cls, tip, rng):
    sc = 0.6 if stage == "crecimiento" else 1.0
    subs = _tips(tip) or [out, out, out]
    heads = Ink()
    stems = ((-10, 0.92), (2, 1.0), (13, 0.85)) if sc == 1 else ((-6, 0.9), (6, 1.0))
    sd = ""
    for i, (dx, hh) in enumerate(stems):
        h = 114 * sc * hh
        p0, p1, p2, p3 = (
            (CX + dx * 0.2, SY - 4),
            (CX + dx * 0.4, SY - h * 0.4),
            (CX + dx, SY - h * 0.75),
            (CX + dx * 1.3, SY - h),
        )
        sd += f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}"
        for j, t in enumerate((0.34, 0.6, 0.84)):
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            side = 1 if (i + j) % 2 else -1
            K.frond(
                subs[j % 3], p.leaf if j % 2 else p.leaf_d, x, y, a + side * 48, 24 - t * 8, 0.9, 3
            )
        if stage in ("flor", "fruto"):
            c = p.fl if stage == "flor" else p.fr
            ends = [polar(*p3, -54 + k * 18, 12) for k in range(7)]
            heads.line(shade(c, 0.25), "".join(f"M{K.P(*p3)}L{K.P(*e)}" for e in ends), 0.7)
            heads.dots(c, [(x, y - 0.6) for x, y in ends], 2)
    out.line(tint(p.leaf, 0.1), sd, 2.2, z=-1)
    for i, a in enumerate((-48, -14, 30)):
        K.frond(subs[i % 3], p.leaf, CX, SY - 4, a, 26 * sc + 6, 0.9, 3)
    _flush_tips(out, tip, subs)
    if stage == "fruto":  # the swollen white bulb at the soil line
        b = sp.root_color
        out.fill(
            b,
            f"M{CX - 17} {SY}c"
            + K.nums(-2, -12, 9, -17, 12, -22)
            + "h10c"
            + K.nums(3, 5, 14, 10, 12, 22)
            + "z",
        )
        out.fill(
            shade(b, 0.15),
            f"M{CX + 2} {SY - 22}h3c"
            + K.nums(3, 5, 14, 10, 12, 22)
            + "h-11c"
            + K.nums(3, -10, -1, -16, -4, -22)
            + "z",
        )
    out.group(cls, heads, z=2)


def _albahaca(sp, p, stage, out, cls, rng):
    sc = 0.72 if stage == "crecimiento" else 1.0
    heads = Ink()
    stems = ((-16, 0.8), (-5, 1.0), (7, 0.95), (17, 0.78)) if sc == 1 else ((-2, 0.86), (3, 1.0))
    specs, tops = [], []
    for dx, hh in stems:
        h = 70 * sc * hh + 8
        p0, p1, p2, p3 = (
            (CX, SY),
            (CX + dx * 0.4, SY - h * 0.4),
            (CX + dx, SY - h * 0.7),
            (CX + dx * 1.2, SY - h),
        )
        out.line(p.stem, f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}", 2.2)
        for t in (0.3, 0.55, 0.78, 0.97):
            x, y = K.bez(p0, p1, p2, p3, t)
            a = K.bez_tangent(p0, p1, p2, p3, t)
            s = (1.25 - t * 0.55) * (1.12 if stage == "fruto" else 1)
            specs += [(x, y, a - 64, 15 * s, 8.4 * s), (x, y, a + 64, 15 * s, 8.4 * s)]
        tops.append((p3, a))
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    out.z = 0
    if stage == "flor":  # tiered white whorls on green spikes
        heads.line(p.leaf_d, "".join(f"M{K.P(*pt)}l{K.nums(0, -20)}" for pt, _ in tops), 1.4)
        heads.dots(
            p.fl,
            [
                (pt[0] + sd * 2.2, pt[1] - 3 - j * 4.6)
                for pt, _ in tops
                for j in range(4)
                for sd in (-1, 1)
            ],
            1.8,
        )
        heads.dots(
            mix(p.fl, "#B9B49F", 0.6),
            [(pt[0] + 2.6, pt[1] - 2.4 - j * 4.6) for pt, _ in tops for j in range(4)],
            1,
        )
    elif stage == "fruto":  # pinched tips: a fresh pair of bright young leaves
        K.leaves(
            heads,
            p.leaf_l,
            None,
            [(pt[0], pt[1], a + d, 10, 5.4) for pt, a in tops for d in (-30, 30)],
            "ovate",
        )
    out.group(cls, heads, z=2)


def aromatic(sp, p, stage, out, cls, tip, rng):
    if sp.habit == "cushion":
        return _lavanda(sp, p, stage, out, cls, rng)
    if sp.habit == "creeping":
        return _menta(sp, p, stage, out, cls, rng)
    if sp.leaf_shape == "feathery":
        return _hinojo(sp, p, stage, out, cls, tip, rng)
    return _albahaca(sp, p, stage, out, cls, rng)


def tall_crop(sp, p, stage, out, cls, tip, rng):
    """Corn: jointed stalk, long arching blades, tassel and husked ears."""
    sc = 0.55 if stage == "crecimiento" else 1.0
    h = 118 * sc
    top = SY - h
    out.fill(p.stem, K.taper([(CX, SY), (CX + 1, SY - h * 0.5), (CX, top)], 4.8, 2.2))
    out.line(
        tint(p.leaf, 0.25),
        "".join(f"M{CX - 2} {K.num(SY - h * t)}h4" for t in (0.2, 0.4, 0.6, 0.8)),
        1,
    )
    for i, t in enumerate((0.12, 0.26, 0.4, 0.54, 0.68, 0.82)):
        side = -1 if i % 2 else 1
        K.leaf(
            out,
            p.leaf,
            p.leaf_d,
            CX,
            SY - h * t,
            side * (40 + t * 10),
            54 * sc * (1.05 - t * 0.35),
            5.4 * sc + 1,
            "strap",
            bend=0.25 * side,
        )
    if stage in ("flor", "fruto"):
        heads = Ink()
        d = f"M{CX} {K.num(top + 4)}V{K.num(top - 14)}"
        for a, ln in ((-38, 16), (-18, 18), (18, 18), (38, 16)):
            ex, ey = polar(CX, top - 2, a, ln)
            mid = polar(CX, top - 2, a * 0.6, ln * 0.6)
            d += f"M{CX} {K.num(top - 2)}Q{K.P(*mid)} {K.P(ex, ey + 6)}"
        heads.line(p.fl, d, 1.6)
        heads.dots(
            shade(p.fl, 0.3),
            [(CX + dx, top - 4 - j * 3) for dx in (-1.2, 1.2) for j in range(4)],
            0.7,
        )
        out.group(cls, heads, z=2)
    if stage == "fruto":
        for x, y, a in ((CX + 6, SY - h * 0.46, 22), (CX - 6, SY - h * 0.32, -20)):
            K.leaf(out, p.fr, p.fr_d, x, y + 12, a, 30, 8, "lanceolate")
            K.leaf(
                out, p.leaf_l, None, x, y + 12, a - 14 * (1 if a > 0 else -1), 26, 4.6, "lanceolate"
            )
            sx, sy = polar(x, y + 12, a, 30)
            out.line(
                "#B5814A",
                f"M{K.P(sx, sy)}q{K.nums(4 if a > 0 else -4, -3, 6 if a > 0 else -6, 1)}",
                1,
            )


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
    # cacti are drawn per species (saphi_art.species_ar.DRAW_KEY)
}


def draw(sp, stage: str, cls: str, tip: str = "") -> str:
    p = Pal(sp)
    out = Ink()
    rng = _rng(sp, stage)
    from saphi_art.species_ar import DRAW_KEY, DRAW_KEY_TIPS

    if stage == "brote":
        sprout(sp, p, out, rng)
    elif sp.key in DRAW_KEY:
        DRAW_KEY[sp.key](sp, p, stage, out, cls, rng)
    elif sp.key in DRAW_KEY_TIPS:
        DRAW_KEY_TIPS[sp.key](sp, p, stage, out, cls, tip)
    else:
        DRAW[sp.archetype](sp, p, stage, out, cls, tip, rng)
    return out.svg()
