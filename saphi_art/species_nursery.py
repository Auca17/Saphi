"""Bodies for the nursery catalog: the ornamentals sold in Mendoza garden
centres (seen on their own labels) plus the cyclamen.

Same canvas and stage grammar as ``species_v4``. Each one is drawn by what
tells it apart on the shelf: hibiscus by its huge flowers, euonymus by its
gold-edged leaves, box by the clipped ball, the rose by thorny canes, the
firethorn by arching branches full of berries, the dipladenia by pink
trumpets on a hoop, golden privet by upright yellow wands and the cyclamen
by swept-back petals over marbled heart leaves.
"""

import math

from saphi_art import ink as K
from saphi_art.archetypes import CX, SY, _star
from saphi_art.ink import WOOD, WOOD_D, WOOD_L, Ink, mix, polar, shade, tint


def _canes(out, color, canes, w):
    """Straightish stems from the ground; returns nothing, one path."""
    out.line(
        color,
        "".join(f"M{K.P(CX + a * 0.08, SY)}L{K.P(*polar(CX, SY, a, ln))}" for a, ln in canes),
        w,
    )


def _petals(ink, color, dark, x, y, r, n=5, ang=0.0):
    """An open flower: ``n`` round petals around (x, y)."""
    ink.dots(
        dark, [polar(x + 0.6, y + 0.8, ang + i * 360 / n, r * 0.56) for i in range(n)], r * 0.5
    )
    ink.dots(color, [polar(x, y, ang + i * 360 / n, r * 0.52) for i in range(n)], r * 0.48)


def _rosa_china(sp, p, stage, out, cls, rng):
    """Big glossy toothed leaves on woody stems; red flowers as wide as a
    hand with the long yellow column sticking out."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    canes = [(a, ln * sc) for a, ln in ((-38, 74), (-20, 92), (-2, 100), (17, 94), (37, 72))]
    _canes(out, WOOD, canes, 2.6)
    back, front = [], []
    for a, ln in canes:
        for j, t in enumerate((0.36, 0.56, 0.76, 0.95)):
            side = 1 if (j + int(a)) % 2 else -1
            spec = (
                *polar(CX, SY, a, ln * t),
                a + side * 62 + rng(-9, 9),
                19 * sc + 3,
                7.4 * sc + 1,
            )
            (back if j % 2 else front).append(spec)
    K.leaves(out, p.leaf_b, None, back, "ovate", serrate=2)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, front, "ovate", serrate=2)
    out.z = 0
    if stage == "crecimiento":
        return
    heads = Ink()
    spots = ((CX - 27, SY - 58), (CX - 3, SY - 88), (CX + 27, SY - 64), (CX + 4, SY - 48))
    if stage == "flor":
        for i, (x, y) in enumerate(spots):
            _petals(heads, p.fl, p.fl_d, x, y, 13 - i % 2, ang=rng(0, 60))
            heads.dots(shade(p.fl, 0.5), [(x, y)], 3)
            heads.line("#F4D35E", f"M{K.P(x, y)}l{K.P(7, 6)}", 1.8)
    else:
        for x, y in spots[1:3]:
            _petals(heads, p.fl, p.fl_d, x, y, 10, ang=20)
            heads.line("#F4D35E", f"M{K.P(x, y)}l{K.P(5, 4)}", 1.6)
        K.leaves(
            heads, p.fl, p.fl_d, [(CX - 26, SY - 50, -30, 11, 3), (CX + 6, SY - 44, 20, 10, 3)]
        )
    out.group(cls, heads, z=2)


def _evonimo(sp, p, stage, out, cls, rng):
    """Dense upright bush; every leaf green with a wide golden edge."""
    young = stage == "crecimiento"
    h, w = (58, 19) if young else (92, 27)
    gold = tint(p.fl, 0.1)
    out.line(WOOD, f"M{CX} {SY}V{SY - h * 0.5:.0f}M{CX} {SY}l-10-24M{CX} {SY}l10-24", 2.6)
    rows = 5 if young else 7
    back = [(CX, SY - h * t, w * f) for t, f in ((0.3, 0.72), (0.55, 0.8), (0.76, 0.62))]
    K.blob(out, p.leaf_b, back)
    specs = []
    for r in range(rows):
        t = r / (rows - 1)
        half = w * (0.72 + 0.5 * math.sin(math.pi * (0.18 + t * 0.72))) * (1 - 0.4 * t * t)
        n = 4 if half > 14 else 3
        for i in range(n):
            dx = -1 + 2 * (i + 0.5 * (r % 2) * 0.7) / (n - 1 + 0.35)
            specs.append((CX + dx * half * 0.82, SY - 12 - (h - 20) * t, dx * 58 + rng(-10, 10)))
    out.z = 1
    K.leaves(out, gold, shade(gold, 0.18), [(x, y, a, 14, 5) for x, y, a in specs], "ovate")
    K.leaves(out, p.leaf, None, [(x, y, a, 10, 2.5) for x, y, a in specs], "ovate")
    out.z = 0
    if stage == "flor":  # tiny greenish-white flowers
        heads = Ink()
        heads.dots("#EEF2CE", [(x + d, y - 3) for x, y, _a in specs[1::4] for d in (-2, 2)], 1.4)
        out.group(cls, heads, z=2)
    elif stage == "fruto":
        heads = Ink()
        for x, y, _a in specs[2::5]:
            heads.dots(p.fr_d, [(x + 2.4, y + 0.6)], 2.4)
            heads.dots(p.fr, [(x + 2, y)], 2)
        out.group(cls, heads, z=2)


def _buxus(sp, p, stage, out, cls, rng):
    """The clipped ball of the nursery: tiny leaves, a perfect round."""
    young = stage == "crecimiento"
    r = 23 if young else 38
    cy = SY - r - (4 if young else 6)
    out.line(
        WOOD_D,
        f"M{CX} {SY}V{cy:.0f}M{CX - 4} {SY}L{CX - 12} {cy:.0f}M{CX + 4} {SY}L{CX + 12} {cy:.0f}",
        3,
    )
    out.dots(p.leaf_b, [(CX, cy)], r)
    out.dots(p.leaf_d, [(CX - r * 0.07, cy - r * 0.08)], r * 0.92)
    out.dots(p.leaf, [(CX - r * 0.16, cy - r * 0.18)], r * 0.76)
    rim, lit = [], []
    for i in range(22 if young else 32):
        a = i * 360 / (22 if young else 32)
        rim.append((*polar(CX, cy, a, r * 0.95), a + rng(-30, 30), 5.4, 2))
    for i in range(16 if young else 34):
        a, t = i * 137.5, math.sqrt((i + 0.5) / 34)
        lit.append((*polar(CX - r * 0.18, cy - r * 0.2, a, r * 0.72 * t), a, 5, 1.9))
    K.leaves(out, p.leaf_d, None, rim, "ovate")
    K.leaves(out, p.leaf_l, None, lit, "ovate")
    if stage == "flor":  # the spring flowers are specks of cream
        heads = Ink()
        heads.dots("#EDEBB4", [(x, y) for x, y, *_ in lit[1::3]], 1.3)
        out.group(cls, heads, z=2)


def _rosal(sp, p, stage, out, cls, rng):
    """Few stiff thorny canes from a woody knuckle, leaflets in fives and
    full many-petalled roses held at the tips."""
    sc = 0.64 if stage == "crecimiento" else 1.0
    canes = [(a, ln * sc) for a, ln in ((-34, 80), (-14, 100), (9, 92), (31, 84))]
    green = mix(p.leaf, WOOD, 0.3)
    _canes(out, green, canes, 2.4)
    out.dots(WOOD_D, [(CX, SY - 3)], 5)
    thorns = ""
    specs = []
    for k, (a, ln) in enumerate(canes):
        for t in (0.2, 0.34, 0.48):
            x, y = polar(CX, SY, a, ln * t)
            thorns += f"M{K.P(x, y)}l{K.P(*polar(0, 0, a + 78 * (1 if t > 0.3 else -1), 3.2))}"
        for j, t in enumerate((0.42, 0.62, 0.8)):
            side = 1 if (j + k) % 2 else -1
            bx, by = polar(CX, SY, a, ln * t)
            la = a + side * 66
            ex, ey = polar(bx, by, la, 9 * sc)
            specs += [
                (ex, ey, la, 9.5, 4.2),
                (ex, ey, la - 62, 8.4, 3.8),
                (ex, ey, la + 62, 8.4, 3.8),
            ]
    out.line(WOOD_D, thorns, 1)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate", serrate=2)
    out.z = 0
    if stage == "crecimiento":
        return
    heads = Ink()
    for k, (a, ln) in enumerate(canes):
        x, y = polar(CX, SY, a, ln)
        if stage == "fruto" and k % 2:
            heads.dots(p.fr_d, [(x, y)], 4.6)
            heads.dots(p.fr, [(x - 0.6, y - 0.6)], 3.8)
            _star(heads, p.leaf_d, None, x, y - 4, 3, inner=0.3)
            continue
        _petals(heads, p.fl, p.fl_d, x, y, 11.5, n=6, ang=k * 17)
        heads.dots(p.fl_l, [(x - 0.6, y - 0.8)], 5.6)
        heads.dots(p.fl, [(x + 0.2, y)], 4.2)
        heads.line(p.fl_d, f"M{K.P(x - 2.2, y)}q2.2-3.4 4.4 0q-2 3-3.2.6", 1.1)
    out.group(cls, heads, z=2)


def _crataegus(sp, p, stage, out, cls, rng):
    """Firethorn: long arching spiny branches loaded with berries."""
    sc = 0.66 if stage == "crecimiento" else 1.0
    arcs = []
    for dx, h in ((-50, 52), (-34, 82), (-10, 102), (16, 98), (38, 76), (50, 44)):
        dx, h = dx * sc, h * sc
        arcs.append(
            (
                (CX, SY),
                (CX + dx * 0.1, SY - h * 0.7),
                (CX + dx * 0.5, SY - h * 1.1),
                (CX + dx, SY - h),
            )
        )
    specs, spots, spines = [], [], ""
    for k, arc in enumerate(arcs):
        out.line(
            mix(WOOD_D, p.leaf, 0.35),
            f"M{K.P(*arc[0])}C{K.P(*arc[1])} {K.P(*arc[2])} {K.P(*arc[3])}",
            2,
        )
        for j, t in enumerate((0.36, 0.56, 0.77, 0.97)):
            x, y = K.bez(*arc, t)
            a = K.bez_tangent(*arc, t)
            side = 1 if j % 2 else -1
            specs.append((x, y, a + side * 50, 11 * sc + 1.5, 3.6))
            specs.append((x, y, a - side * 64, 9 * sc + 1.5, 3.2))
            if j in (1, 3):
                spines += f"M{K.P(x, y)}l{K.P(*polar(0, 0, a - side * 84, 5))}"
            if j > 1 and (k + j) % 4:
                spots.append((x + 1, y + 3))
    out.line(WOOD_L, spines, 0.9)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    out.z = 0
    if stage == "crecimiento":
        return
    heads = Ink()
    ring = ((0, 0), (3.6, 1), (-3.2, 1.6), (0.6, 3.9))
    pts = [(x + dx, y + dy) for x, y in spots for dx, dy in ring]
    if stage == "flor":
        heads.dots(p.fl_d, [(x + 0.4, y + 0.6) for x, y in pts], 2.2)
        heads.dots(p.fl, pts, 1.9)
    else:
        heads.dots(p.fr_d, [(x + 0.4, y + 0.6) for x, y in pts], 2.5)
        heads.dots(p.fr, pts, 2.1)
        heads.dots(p.fr_l, [(x - 0.7, y - 0.7) for x, y in pts[::2]], 0.6)
    out.group(cls, heads, z=2)


def _dipladenia(sp, p, stage, out, cls, rng):
    """Twining on a wire hoop: paired glossy leaves and pink trumpets."""
    young = stage == "crecimiento"
    h, w = (58, 17) if young else (100, 30)
    out.line(
        mix(WOOD_L, "#FFFFFF", 0.3),
        f"M{CX - w} {SY}V{SY - h + w}a{w} {w} 0 0 1 {2 * w} 0V{SY}",
        1.8,
    )
    pts = [(CX - w, SY - i * (h - w) / 4) for i in range(5)]
    pts += [polar(CX, SY - h + w, a, w) for a in (-50, -18, 18, 50)]
    if not young:
        pts += [(CX + w, SY - i * (h - w) / 4) for i in range(4, -1, -1)]
    vine = "".join(
        f"{'M' if i == 0 else 'L'}{K.P(x + (2.4 if i % 2 else -2.4), y)}"
        for i, (x, y) in enumerate(pts)
    )
    out.line(p.stem, vine, 1.8)
    specs = []
    for i, (x, y) in enumerate(pts):
        tilt = rng(-14, 14)
        specs += [(x, y, a + tilt, 13, 4.8) for a in ((-72, 72) if i % 2 else (-40, 44))]
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    out.z = 0
    if young:
        return
    heads = Ink()
    where = (1, 4, 6, 8, 10, 12) if stage == "flor" else (4, 10)
    for i in where:
        x, y = pts[i]
        x += 5 if i % 2 else -5
        _petals(heads, p.fl, p.fl_d, x, y, 8.6, ang=i * 13)
        heads.dots("#F7E3A1", [(x, y)], 2)
    if stage == "fruto":  # paired thin pods
        heads.line(p.fr, "".join(f"M{K.P(*pts[i])}q-3 9-6 17m6-17q3 9 5 17" for i in (2, 7, 11)), 2)
    out.group(cls, heads, z=2)


def _ligustrina(sp, p, stage, out, cls, rng):
    """Golden privet: straight upright wands with opposite yellow leaves."""
    sc = 0.6 if stage == "crecimiento" else 1.0
    canes = [
        (a, ln * sc)
        for a, ln in ((-27, 74), (-18, 96), (-9, 88), (0, 108), (9, 92), (18, 100), (27, 70))
    ]
    _canes(out, WOOD_L, canes, 1.7)
    low, top = [], []
    for k, (a, ln) in enumerate(canes):
        n = 5 if sc == 1 else 4
        for j in range(n):
            t = 0.3 + 0.68 * j / (n - 1)
            x, y = polar(CX, SY, a, ln * t)
            for s in (-52, 52):
                (top if (k + j) % 2 else low).append((x, y, a + s, 10.5, 3.7))
    K.leaves(out, p.leaf_d, None, low, "ovate")
    out.z = 1
    K.leaves(out, p.leaf, shade(p.leaf, 0.16), top, "ovate")
    out.z = 0
    if stage == "crecimiento":
        return
    heads = Ink()
    for a, ln in canes[1::2]:
        tip = [polar(CX, SY, a, ln + d) for d in (0, 3.4, 6.6)]
        if stage == "flor":
            heads.dots(p.fl_d, [(x + s, y) for x, y in tip[:2] for s in (-2.6, 2.6)], 2)
            heads.dots(p.fl, [*tip, *((x + s, y + 2) for x, y in tip[:2] for s in (-2, 2))], 1.8)
        else:
            heads.dots(p.fr, [(x + s, y + 1) for x, y in tip for s in (-1.8, 1.8)], 1.8)
    out.group(cls, heads, z=2)


def _ciclamen(sp, p, stage, out, cls, rng):
    """Low mound of marbled heart leaves; each flower alone on a bent
    stalk, petals swept back like wings. The tuber shows at soil level."""
    sc = 0.72 if stage == "crecimiento" else 1.0
    out.fill(shade("#8A5B3B", 0.15), K.ellipse_d(CX, SY - 1, 11 * sc, 4.6 * sc))
    stalks, specs = "", []
    for a, ln in ((-76, 34), (-52, 40), (76, 34), (52, 40), (-26, 36), (26, 36), (0, 30)):
        x, y = polar(CX, SY - 3, a, ln * sc * 0.72)
        stalks += f"M{CX} {SY - 3}L{K.P(x, y)}"
        specs.append((x, y, a * 1.15, 19 * sc, 9.6 * sc))
    out.line(mix(p.fl, WOOD, 0.45), stalks, 1.6)
    K.leaves(out, p.leaf, p.leaf_d, specs, "heart")
    silver = mix(p.leaf, "#E6EFE2", 0.62)
    marks = [(*polar(x, y, a, ln * 0.2), a, ln * 0.6, w * 0.5) for x, y, a, ln, w in specs]
    K.leaves(out, silver, None, marks, "heart")
    inner = [(*polar(x, y, a, ln * 0.26), a, ln * 0.42, w * 0.3) for x, y, a, ln, w in specs]
    K.leaves(out, p.leaf_d, None, inner, "heart")
    if stage == "crecimiento":
        return
    heads = Ink()
    tops = ((-20, 58), (-7, 76), (8, 66), (21, 52), (0, 50))
    if stage == "fruto":
        tops = tops[1:4]
    stem = mix(p.fl, p.leaf, 0.4)
    for dx, h in tops:
        x, y = CX + dx, SY - h
        heads.line(stem, f"M{K.P(CX + dx * 0.2, SY - 14)}Q{K.P(x, SY - h * 0.6)} {K.P(x, y)}", 1.5)
        wings = [(x, y + 1, a, 15, 4) for a in (-46, -16, 16, 46)]
        K.leaves(heads, p.fl, p.fl_d, wings, "ovate")
        heads.dots(shade(p.fl, 0.35), [(x, y + 2)], 2.6)
    if stage == "fruto":
        heads.dots(p.fr, [(CX - 17, SY - 9), (CX + 18, SY - 8)], 3.4)
    out.group(cls, heads, z=2)


DRAW_KEY_NURSERY = {
    "hibiscus-rosa-sinensis": _rosa_china,
    "euonymus-japonicus": _evonimo,
    "buxus-sempervirens": _buxus,
    "rosa-x-hybrida": _rosal,
    "pyracantha-crenatoserrata": _crataegus,
    "mandevilla-sanderi": _dipladenia,
    "ligustrum-ovalifolium": _ligustrina,
    "cyclamen-persicum": _ciclamen,
}
