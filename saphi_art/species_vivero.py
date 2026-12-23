"""Bodies for the second nursery round: the plants photographed on the
shelves of a Mendoza garden centre (December 2026).

The plants here need far fewer than sixty skeletons. Each one picks a build (a
bush of canes, a leafy mound, a fan of blades, creeping runners, an indoor
tree, a palm...) in ``FORMS`` and gives the parts that tell it apart on the
shelf: leaf outline and size, a second leaf colour, the flower and how high
it stands. The few plants with a skeleton of their own have a drawer.

Same canvas and stage grammar as ``species_v4``.
"""

import math

from saphi_art import ink as K
from saphi_art.archetypes import CX, SY, _star
from saphi_art.ink import WOOD, WOOD_D, WOOD_L, Ink, mix, polar, shade, tint
from saphi_art.species_nursery import _petals

# --- Flowers and seed heads -----------------------------------------------------


def _daisy(ink, p, x, y, r, ang, n=9, eye="#E3B23C"):
    K.needles(ink, p.fl, [(x, y, ang + i * 360 / n, r * 0.84) for i in range(n)], r * 0.34)
    ink.dots(eye, [(x, y)], r * 0.32)


def _spike(ink, p, x, y, r, ang):
    """A tapering spike of florets, ``r`` long, growing along ``ang``."""
    K.leaves(ink, p.fl, p.fl_d, [(x, y, ang, r * 1.06, r * 0.2)], "spike", serrate=4)


def _cluster(ink, p, x, y, r, ang):
    """A round head of small florets, dark below and lit on top."""
    ink.dots(p.fl_d, [(x + 0.6, y + 0.8)], r * 0.86)
    ink.dots(p.fl, [polar(x, y, ang + i * 60, r * 0.58) for i in range(6)], r * 0.36)
    ink.dots(p.fl_l, [(x - r * 0.2, y - r * 0.25)], r * 0.26)


def _plate(ink, p, x, y, r, ang):
    """A flat-topped head (yarrow)."""
    for k, color in ((1.4, p.fl_d), (0, p.fl)):
        ink.dots(color, [(x + (i - 2) * r * 0.46, y + k - (2 - abs(i - 2))) for i in range(5)], 2.6)


def _bracts(ink, p, x, y, r, ang):
    """Poinsettia: a star of pointed coloured leaves around tiny yellow beads."""
    K.leaves(ink, p.fl_d, None, [(x, y, ang + 36 + i * 72, r, r * 0.27) for i in range(5)])
    K.leaves(ink, p.fl, None, [(x, y, ang + i * 72, r * 0.86, r * 0.27) for i in range(5)])
    ink.dots("#E8C43A", [(x - 1.4, y), (x + 1.4, y), (x, y - 1.4)], 1)


def _five(ink, p, x, y, r, ang):
    _petals(ink, p.fl, p.fl_d, x, y, r, ang=ang)
    ink.dots("#F2D67A", [(x, y)], r * 0.2)


def _trumpet(ink, p, x, y, r, ang):
    """Petunia: a wide round funnel with a dark throat."""
    ink.dots(p.fl_d, [(x + 0.6, y + 0.8)], r * 0.9)
    ink.dots(p.fl, [polar(x, y, ang + i * 72, r * 0.42) for i in range(5)], r * 0.5)
    ink.dots(shade(p.fl, 0.45), [(x, y)], r * 0.24)


def _double(ink, p, x, y, r, ang):
    """Carnation, marigold, gardenia: a full head of many petals."""
    _petals(ink, p.fl, p.fl_d, x, y, r, n=7, ang=ang)
    ink.dots(p.fl_d, [(x + 0.4, y + 0.5)], r * 0.5)
    ink.dots(p.fl, [polar(x, y, ang + i * 120, r * 0.2) for i in range(3)], r * 0.26)


def _tubes(ink, p, x, y, r, ang):
    """Sage flowers: thin paired tubes along the end of the stem."""
    ink.line(p.stem, f"M{K.P(*polar(x, y, ang, -r * 0.4))}L{K.P(*polar(x, y, ang, r * 0.7))}", 1)
    for color, steps in ((p.fl_d, (0,)), (p.fl, (1, 2))):
        specs = []
        for i in steps:
            bx, by = polar(x, y, ang, r * (i * 0.4 - 0.35))
            side = 1 if i % 2 else -1
            specs.append((bx, by, ang + side * 48, r * 0.62 * (1.1 - i * 0.1), r * 0.16))
            specs.append((bx, by, ang - side * 74, r * 0.46, r * 0.14))
        K.leaves(ink, color, None, specs, "petal")


def _drop(ink, p, x, y, r, ang):
    """Hanging begonia flowers: two round wings under a bent stalk."""
    K.leaves(ink, p.fl, p.fl_d, [(x, y, 180 + s, r, r * 0.42) for s in (-34, 34)], "round")
    ink.dots("#F0CF5A", [(x, y + r * 0.45)], r * 0.18)


def _crocus(ink, p, x, y, r, ang):
    """Zephyr lily: an open cup of six pointed petals on a bare stalk."""
    K.leaves(ink, p.fl_d, None, [(x, y, ang + a, r, r * 0.2) for a in (-62, 62, 0)], "petal")
    K.leaves(ink, p.fl, None, [(x, y, ang + a, r, r * 0.2) for a in (-36, 36)], "petal")
    ink.dots("#E3B23C", [(x, y - r * 0.2)], r * 0.16)


def _orchid(ink, p, x, y, r, ang):
    K.leaves(ink, p.fl, None, [(x, y, ang + i * 72, r, r * 0.24) for i in range(5)], "petal")
    ink.dots("#A8324A", [(x, y + r * 0.24)], r * 0.26)


HEADS = {
    "daisy": _daisy,
    "spike": _spike,
    "cluster": _cluster,
    "plate": _plate,
    "bracts": _bracts,
    "five": _five,
    "trumpet": _trumpet,
    "double": _double,
    "tubes": _tubes,
    "drop": _drop,
    "crocus": _crocus,
    "orchid": _orchid,
}


def _seeds(ink, p, kind, x, y, r, ang):
    """The dry or fruiting stage of a flower head."""
    if kind == "berry":
        pts = [polar(x, y, ang + a, r * 0.42) for a in (0, 120, 240)]
        ink.dots(p.fr_d, [(a + 0.5, b + 0.7) for a, b in pts], 2.6)
        ink.dots(p.fr, pts, 2.2)
    elif kind == "pod":
        K.leaves(ink, p.fr, p.fr_d, [(x, y, ang + s, r * 1.1, r * 0.16) for s in (-16, 16)])
    elif kind == "spike":
        pts = [polar(x, y, ang, r * i / 4) for i in range(5)]
        ink.dots(p.fr_d, pts, r * 0.1 + 0.5)
        ink.dots(p.fr, pts[::2], r * 0.1)
    elif kind == "fluff":
        ink.dots(tint(p.fr, 0.35), [polar(x, y, i * 60, r * 0.45) for i in range(6)], r * 0.24)
        ink.dots(p.fr_d, [(x, y)], r * 0.3)
    else:  # a dry brown head
        ink.dots(p.fr_d, [(x, y + 0.6)], r * 0.44)
        _star(ink, p.fr, None, x, y, r * 0.62, ang=ang, inner=0.6, n=7)


def _heads(f, p, stage, out, cls, spots):
    """Flowers, or what is left of them, at ``spots`` = [(x, y, ang)]."""
    heads = Ink()
    r = f.get("r", 7)
    for i, (x, y, ang) in enumerate(spots):
        if stage == "flor":
            more = {"eye": f["eye"]} if "eye" in f else {}
            HEADS[f["head"]](heads, p, x, y, r, ang, **more)
        elif i % 3 != 2 or len(spots) < 4:
            _seeds(heads, p, f.get("seed", "dry"), x, y, r, ang)
    out.group(cls, heads, z=3)


def _leafset(f, p, out, specs, serrate=None, color=None):
    """Leaves with the plant's second colour: a wide ``edge`` around the
    leaf, or a ``heart`` of another colour in its middle."""
    if f.get("clover"):
        # three round leaflets around the tip of each stalk
        specs = [(x, y, a + k, ln * 0.66, w) for x, y, a, ln, w in specs for k in (-72, 0, 72)]
        K.leaves(out, color or p.leaf, None, specs, "round")
        return
    prof = f.get("prof", "ovate")
    teeth = f.get("teeth", 0) if serrate is None else serrate
    if f.get("lobes"):
        out.fill(
            color or p.leaf,
            "".join(K.lobed_d(x, y, a, ln, f["lobes"], 0.42) for x, y, a, ln, _w in specs),
        )
        return
    edge = f.get("edge")
    K.leaves(out, edge or p.leaf, None if edge else p.leaf_d, specs, prof, serrate=teeth)
    inner = p.leaf if edge else f.get("heart")
    if inner:
        small = [(*polar(x, y, a, ln * 0.12), a, ln * 0.7, w * 0.58) for x, y, a, ln, w in specs]
        K.leaves(out, inner, None, small, prof)


def _fresh(f, p, stage, out, cls, specs):
    """Foliage plants with no showy flower: a flush of pale new leaves in
    the growing season, and none once it settles."""
    sub = Ink()
    color = f.get("new") or tint(p.leaf, 0.32)
    if stage == "flor":
        K.leaves(
            sub,
            color,
            None if f["build"] == "creep" else shade(color, 0.16),
            specs,
            f.get("prof", "ovate"),
        )
    else:
        K.leaves(sub, p.leaf_d, None, specs, f.get("prof", "ovate"))
        if f.get("seed") == "berry":
            for x, y, *_ in specs[::2]:
                sub.dots(p.fr, [(x + 2, y + 3), (x - 2, y + 4)], 2)
    out.group(cls, sub, z=3)


# --- Builds ---------------------------------------------------------------------


def _bush(sp, f, p, stage, out, cls, rng):
    """Woody or leafy canes from the ground with leaves in pairs."""
    sc = 0.6 if stage == "crecimiento" else 1.0
    n, spread, h = f.get("canes", 7), f.get("spread", 74), f["h"]
    ln, w = f["leaf"]
    nodes = f.get("nodes", 4)
    if sc < 1 and nodes > 3:
        nodes -= 1  # a young bush carries fewer leaves
    canes = []
    for i in range(n):
        a = -spread / 2 + spread * i / (n - 1) + rng(-3, 3)
        canes.append((a, h * sc * (1 - 0.28 * abs(a) / (spread / 2)) * rng(0.92, 1.04)))
    if f.get("stagger"):  # flowers at two heights, not in one arch
        canes = [(a, c * (0.74 if i % 2 else 1)) for i, (a, c) in enumerate(canes)]
    if f.get("mass"):
        k = h * sc
        K.blob(
            out,
            p.leaf_b,
            [
                (CX, SY - k * 0.58, k * 0.3),
                (CX - k * 0.24, SY - k * 0.42, k * 0.24),
                (CX + k * 0.24, SY - k * 0.42, k * 0.24),
            ],
        )
    stem = f.get("stem") or mix(p.leaf_d, WOOD, 0.5)
    out.line(
        stem,
        "".join(f"M{K.P(CX + a * 0.09, SY)}L{K.P(*polar(CX, SY, a, c))}" for a, c in canes),
        f.get("sw", 2),
    )
    low, top = [], []
    for k, (a, c) in enumerate(canes):
        for j in range(nodes):
            t = f.get("from", 0.3) + (0.97 - f.get("from", 0.3)) * j / (nodes - 1)
            x, y = polar(CX, SY, a, c * t)
            for s in (-1, 1):
                spec = (
                    x,
                    y,
                    a + s * f.get("open", 56) + rng(-7, 7),
                    ln * (0.72 + 0.28 * sc),
                    w * (0.72 + 0.28 * sc),
                )
                (top if (j + k) % 2 else low).append(spec)
    if not f.get("edge") and not f.get("lobes"):
        K.leaves(out, p.leaf_d, None, low, f.get("prof", "ovate"))  # behind: no teeth
    else:
        _leafset(f, p, out, low)
    out.z = 1
    _leafset(f, p, out, top)
    out.z = 0
    if stage == "crecimiento":
        return
    if not f.get("head"):
        _fresh(
            f, p, stage, out, cls, [(*polar(CX, SY, a, c), a, ln * 0.8, w * 0.8) for a, c in canes]
        )
        return
    lift = f.get("lift", 0)
    use = canes[f.get("skip", 0) :: f.get("every", 1)]
    if lift > 3:
        out.line(
            mix(p.stem, p.leaf, 0.3),
            "".join(
                f"M{K.P(*polar(CX, SY, a, c))}L{K.P(*polar(CX, SY, a, c + lift))}" for a, c in use
            ),
            1.4,
        )
    spots = [(*polar(CX, SY, a, c + lift), a) for a, c in use]
    if f.get("side"):  # flowers down the branches too
        spots += [(*polar(CX, SY, a, c * 0.66), a) for a, c in canes[1::2]]
    _heads(f, p, stage, out, cls, spots)


def _mound(sp, f, p, stage, out, cls, rng):
    """A low dome of leaves that hides its stems; flowers above or on it."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    w, h, n = f["w"] * sc, f["h"] * sc, f.get("n", 26)
    n = round(n * (0.6 if sc < 1 else 1))
    ln, lw = f["leaf"]
    ln, lw = ln * (0.7 + 0.3 * sc), lw * (0.7 + 0.3 * sc)
    out.fill(
        p.leaf_b,
        f"M{K.P(CX - w * 0.86, SY)}Q{K.P(CX - w * 0.8, SY - h * 0.9)} {K.P(CX, SY - h * 0.86)}Q{K.P(CX + w * 0.8, SY - h * 0.9)} {K.P(CX + w * 0.86, SY)}z",
    )
    back, front = [], []
    for i in range(n):
        t = math.sqrt((i + 0.5) / n)
        a = -86 + (i * 137.508) % 172
        x = CX + w * 0.8 * t * math.sin(math.radians(a))
        y = SY - 3 - h * 0.8 * t * math.cos(math.radians(a))
        lean = a if t > 0.5 else rng(-70, 70)
        ang = lean + rng(-16, 16)
        # a low leaf lies flat on the soil instead of dipping under it
        flat = 90 - math.degrees(math.asin(min(1, lw * 0.9 / ln)))
        if SY - y < ln * 0.6:
            ang = max(-flat, min(flat, ang))
        y = min(y, SY - lw * 0.7)
        (back if t > 0.72 else front).append((x, y, ang, ln, lw))
    if f.get("edge") or f.get("lobes") or f.get("heart"):
        _leafset(f, p, out, back)
    else:
        K.leaves(out, p.leaf_d, None, back, f.get("prof", "ovate"), serrate=0)
    out.z = 1
    _leafset(f, p, out, front)
    if not f.get("edge") and not f.get("heart") and not f.get("lobes"):
        lit = [(x, y, a, v * 0.62, u * 0.6) for x, y, a, v, u in front[1::3]]
        K.leaves(out, p.leaf_l, None, lit, f.get("prof", "ovate"))
    out.z = 0
    if stage == "crecimiento":
        return
    count = f.get("blooms", 7)
    if not f.get("head"):
        _fresh(f, p, stage, out, cls, [(x, y, a, v, u) for x, y, a, v, u in back[::2]])
        return
    spots, stalks = [], ""
    lift = f.get("lift", 4)
    for i in range(count):
        a = -66 + 132 * i / (count - 1)
        reach = 1 if i % 2 else 0.72
        bx = CX + w * 0.82 * reach * math.sin(math.radians(a))
        by = SY - 3 - h * 0.86 * reach * math.cos(math.radians(a))
        x, y = bx + a * 0.05 * lift / 8, by - lift
        spots.append((x, y, a * 0.4))
        stalks += f"M{K.P(bx, by)}L{K.P(x, y)}"
    if lift > 5:
        out.line(f.get("stalk") or mix(p.stem, p.leaf, 0.4), stalks, 1.3, z=2)
    _heads(f, p, stage, out, cls, spots)


def _blades(sp, f, p, stage, out, cls, rng):
    """Straps or swords from one base: how stiff they stand is the plant."""
    sc = 0.8 if stage == "crecimiento" else 1.0
    n = max(5, round(f.get("n", 13) * (0.65 if sc < 1 else 1)))
    spread, h, w = f.get("spread", 130), f["h"] * sc, f["w"] * (0.75 + 0.25 * sc)
    prof = f.get("prof", "strap")
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    specs = []
    for i in order:
        a = -spread / 2 + spread * i / (n - 1) + rng(-4, 4)
        length = h * (1 - f.get("low", 0.2) * abs(a) / 90) * rng(0.9, 1.06)
        specs.append((CX + a * 0.05, SY - 1, a, length, w, a * f.get("arch", 0.0) / 90))
    edge = f.get("edge")
    for k, (x, y, a, length, wd, bend) in enumerate(specs):
        out.z = k * 0.01
        one = [(x, y, a, length, wd)]
        body = edge or (p.leaf if k % 3 or sc < 1 else shade(p.leaf, 0.14))
        K.leaves(out, body, None if edge else p.leaf_d, one, prof, bend=bend)
        if edge or f.get("stripe"):
            K.leaves(
                out,
                f.get("stripe") or p.leaf,
                None,
                [(x, y, a, length * 0.95, wd * (0.66 if edge else 0.56))],
                prof,
                bend=bend,
            )
        if f.get("bands"):  # snake plant: dark cross bands up each sword
            d = ""
            for j in range(1, 6):
                bx, by = polar(x, y, a, length * j / 6.6)
                d += f"M{K.P(bx - wd * 0.26, by)}q{K.nums(wd * 0.26, -1.8, wd * 0.52, 0)}"
            out.line(f["bands"], d, 1.5)
        if f.get("spots"):  # aloe: pale flecks and teeth
            pts = [polar(x, y, a, length * t) for t in (0.3, 0.46, 0.62)]
            out.dots(
                p.leaf_l, [(q + s, r) for (q, r), s in zip(pts, (1, -1, 0.6), strict=True)], 0.9
            )
    out.z = 0
    if stage == "crecimiento":
        return
    if f.get("runners"):  # spider plant: babies hanging from thin wands
        sub, d = Ink(), ""
        for s in (-1, 1):
            ex, ey = CX + s * 42, SY - (26 if s < 0 else 34)
            d += f"M{CX} {SY - 20}Q{K.P(CX + s * 26, SY - 74)} {K.P(ex, ey)}"
            if stage == "fruto":
                K.leaves(
                    sub,
                    p.leaf,
                    p.leaf_d,
                    [(ex, ey, a, 13, 2) for a in (-110, -60, -20, 20, 60, 110)],
                    "strap",
                )
            else:
                _star(sub, p.fl, None, ex, ey, 4.4, inner=0.4, n=6)
                _star(sub, p.fl, None, ex - s * 6, ey - 15, 3.8, inner=0.4, n=6)
        out.line("#C9CF8A", d, 1.3, z=2)
        out.group(cls, sub, z=3)
        return
    if not f.get("head"):
        extra = [(x, y, a * 0.5, length * 1.04, wd * 0.5) for x, y, a, length, wd, _b in specs[-1:]]
        _fresh(f, p, stage, out, cls, extra)
        return
    spots, stalks = [], ""
    for a, length in f["stalks"]:
        x, y = polar(CX, SY, a, length)
        stalks += f"M{CX} {SY - 4}Q{K.P(CX + a * 0.1, SY - length * 0.6)} {K.P(x, y)}"
        spots.append((x, y, a))
        for j in range(1, f.get("along", 1)):  # several flowers down the stalk
            bx, by = polar(CX, SY, a * 0.94, length * (1 - 0.17 * j))
            spots.append((bx + (5 if j % 2 else -5), by, a + (50 if j % 2 else -50)))
    out.line(f.get("stalk") or mix(p.stem, p.leaf, 0.4), stalks, f.get("sw", 1.6), z=2)
    _heads(f, p, stage, out, cls, spots)


def _creep(sp, f, p, stage, out, cls, rng):
    """Runners along the ground, with leaves on both sides."""
    sc = 0.58 if stage == "crecimiento" else 1.0
    ln, lw = f["leaf"]
    rise = f.get("rise", 10)
    reach = min(52, 62 - ln * 0.9) * sc
    runs = [
        (-1, 1.0, 0.7),
        (1, 1.0, 0.8),
        (-1, 0.74, 1.5),
        (1, 0.78, 1.4),
        (-1, 0.4, 2),
        (1, 0.42, 2.1),
    ]
    d, low, top, tips = "", [], [], []
    for k, (s, far, up) in enumerate(runs):
        p0, p1 = (CX, SY - 2), (CX + s * reach * far * 0.3, SY - rise * up * 1.5 * sc)
        p2, p3 = (
            (CX + s * reach * far * 0.75, SY - rise * up * 1.3 * sc),
            (
                CX + s * reach * far,
                SY - 3 - rise * (up - 0.6) * 0.8 * sc,
            ),
        )
        d += f"M{K.P(*p0)}C{K.P(*p1)} {K.P(*p2)} {K.P(*p3)}"
        for j in range(f.get("nodes", 5)):
            t = 0.14 + 0.86 * j / (f.get("nodes", 5) - 1)
            x, y = K.bez(p0, p1, p2, p3, t)
            side = 1 if j % 2 else -1
            size = 1.0 - 0.25 * t
            stalk = f.get("petiole", 0)
            a = side * 34 + s * 26 + rng(-18, 18)
            bx, by = polar(x, y, a, stalk)
            if stalk:
                d += f"M{K.P(x, y)}L{K.P(bx, by)}"
            (top if k > 1 else low).append((bx, by, a, ln * size, lw * size))
            if j % 2 and k < 4:
                (top if k > 1 else low).append((x, y, -a * 1.6, ln * size * 0.8, lw * size * 0.8))
        tips.append((*K.bez(p0, p1, p2, p3, 0.72), s * 14))
        tips.append((*K.bez(p0, p1, p2, p3, 0.34), s * -10))
    out.line(f.get("stem") or p.stem, d, 1.5)
    out.z = 1
    _leafset(f, p, out, low, color=p.leaf_d)
    out.z = 1.5
    _leafset(f, p, out, top)
    out.z = 0
    if stage == "crecimiento":
        return
    if not f.get("head"):
        _fresh(f, p, stage, out, cls, [(x, y, a, ln * 0.8, lw * 0.8) for x, y, a in tips])
        return
    lift = f.get("lift", 8)
    tips = tips[: f.get("blooms", 10)]
    out.line(
        p.stem, "".join(f"M{K.P(x, y)}L{K.P(x + a * 0.1, y - lift)}" for x, y, a in tips), 1.1, z=2
    )
    _heads(f, p, stage, out, cls, [(x + a * 0.1, y - lift, a) for x, y, a in tips])


def _indoor(sp, f, p, stage, out, cls, rng):
    """A pot-grown tree: a slim trunk (or a braid) under few, big leaves."""
    young = stage == "crecimiento"
    h = f["h"] * (0.6 if young else 1)
    ln, lw = f["leaf"]
    ln, lw = (ln * 0.78, lw * 0.78) if young else (ln, lw)
    bare = f.get("bare", 0.4)
    trunk = f.get("trunk", 4)
    if f.get("braid"):
        for s, c in ((1, WOOD_D), (-1, WOOD_L)):
            d = f"M{K.P(CX + s * 4, SY)}"
            step = h * bare / 3
            for j in range(3):
                e = s if j % 2 else -s
                d += f"Q{K.P(CX + s * (5 if j % 2 == 0 else -5), SY - step * (j + 0.5))} {K.P(CX + e * 3, SY - step * (j + 1))}"
            out.line(c, d, 4 if not young else 3)
    else:
        lean = f.get("lean", 3)
        pts = [(CX, SY), (CX + lean, SY - h * 0.5), (CX, SY - h * 0.96)]
        out.fill(WOOD, K.taper(pts, trunk * (0.7 if young else 1), 1.6))
    if young:  # a whip with a few leaves up high, not a small copy of the tree
        bare = 0.62
    nodes = round(f.get("nodes", 9) * (0.42 if young else 1))
    low, top, limbs, fresh = [], [], "", []
    for i in range(nodes):
        t = bare + (1 - bare) * i / max(1, nodes - 1)
        s = 1 if i % 2 else -1
        limb = f.get("limb", 12) * (1.15 - 0.75 * (t - bare) / (1 - bare)) * (0.6 if young else 1)
        if f.get("weep") and i % 3 == 1:
            limb *= 0.45  # inner twigs fill the middle of the head
        a = s * f.get("open", 62) * (1.1 - 0.5 * t)
        bx, by = CX, SY - h * t * 0.96
        ex, ey = polar(bx, by, a, limb)
        limbs += f"M{K.P(bx, by)}L{K.P(ex, ey)}"
        fan = f.get("fan", (0,))
        for k, da in enumerate(fan):
            spec = (ex, ey, a + da + rng(-6, 6) + f.get("droop", 0) * s, ln * rng(0.88, 1.06), lw)
            (top if (i + k) % 2 else low).append(spec)
    out.line(WOOD, limbs, 1.6, z=0.4)
    out.z = 0.5
    _leafset(f, p, out, low)
    out.z = 1
    _leafset(f, p, out, top)
    if f.get("veins"):
        d = "".join(
            f"M{K.P(x, y)}L{K.P(*polar(x, y, a, v * 0.86))}" for x, y, a, v, _w in top + low
        )
        out.line(f["veins"], d, 0.9)
    out.z = 0
    if young:
        return
    fresh = [(CX, SY - h * 0.94, a, ln * 0.8, lw * 0.72) for a in f.get("tip", (-24, 20))]
    _fresh(f, p, stage, out, cls, fresh)


# --- Skeletons of their own -------------------------------------------------------


def _palm(sp, f, p, stage, out, cls, rng):
    """King palm: a ringed grey trunk, a smooth green sleeve, arching fronds.
    ``shag`` is a short palm instead, its trunk rough with old leaf bases."""
    shag, reach = f.get("shag"), f.get("reach", 1)
    young = stage == "crecimiento"
    h = (22 if shag else 34) if young else f.get("h", 74)
    top = SY - h
    if shag:
        out.fill(shag, K.taper([(CX, SY), (CX, SY - h * 0.5), (CX, top)], 11, 9))
        rows = range(int(h / 6))
        out.line(
            shade(shag, 0.28),
            "".join(f"M{CX - 5.5} {SY - 3 - i * 6}l5.5 -3.4l5.5 3.4" for i in rows),
            1.3,
        )
    elif not young:
        out.fill("#A79C8B", K.taper([(CX, SY), (CX, SY - h * 0.5), (CX, top + 10)], 8, 5))
        out.line("#857A6B", "".join(f"M{CX - 3} {SY - 6 - i * 7}h6" for i in range(8)), 0.8)
    if not shag:
        out.fill(p.leaf_l, K.taper([(CX, top + (16 if not young else 30)), (CX, top)], 7, 3))
    fronds = (-96, -62, -30, 0, 32, 64, 98) if not young else (-58, -24, 20, 56)
    ribs, leaflets = "", []
    for k, a in enumerate(fronds):
        ln = (46 if not young else 38) * rng(0.92, 1.05) * reach
        p0, p1 = (CX, top + 2), polar(CX, top, a * 0.55, ln * 0.62)
        p3 = (CX + ln * math.sin(math.radians(a)), top - ln * 0.62 * math.cos(math.radians(a)) + 8)
        ribs += f"M{K.P(*p0)}Q{K.P(*p1)} {K.P(*p3)}"
        for j in range(2, 9):
            t = j / 8.5
            x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p3[0]
            y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p3[1]
            leaflets.append((k, x, y, 180 + 38 * (1 if a < 0 else -1), 13 * (1.1 - t * 0.6)))
            leaflets.append((k, x, y, a * 0.8 + (24 if a >= 0 else -24), 9 * (1.1 - t * 0.6)))
    K.needles(out, p.leaf_d, [(x, y, a, ln) for k, x, y, a, ln in leaflets if k % 2], 1.5)
    out.line(p.leaf_l, ribs, 1.4)
    K.needles(out, p.leaf, [(x, y, a, ln) for k, x, y, a, ln in leaflets if not k % 2], 1.6)
    if young:
        return
    heads = Ink()
    d = "".join(
        f"M{K.P(CX + s * 2, top + 18)}q{K.nums(s * 9, 4, s * 13, 20)}" for s in (-1, -0.5, 0.5, 1)
    )
    heads.line(p.fl if stage == "flor" else "#B9A77E", d, 2.4)
    if stage == "fruto":
        heads.dots(
            p.fr,
            [(CX + s * 12, top + 26 + j * 6) for s in (-1, 0.55, 1, -0.55) for j in range(3)],
            1.9,
        )
    out.group(cls, heads, z=3)


def _ponytail(sp, f, p, stage, out, cls, rng):
    """Nolina: a bottle-swollen foot and a fountain of thin hanging leaves."""
    young = stage == "crecimiento"
    k = 0.6 if young else 1.0
    out.fill(WOOD_L, K.ellipse_d(CX, SY - 8 * k, 17 * k, 11 * k))
    out.fill(
        WOOD, K.taper([(CX, SY - 10 * k), (CX, SY - 30 * k), (CX + 1, SY - 62 * k)], 16 * k, 5 * k)
    )
    out.line(WOOD_D, f"M{K.P(CX - 9 * k, SY - 5)}q{K.nums(9 * k, 4, 18 * k, 0)}", 1)
    y0 = SY - 62 * k
    for z, color, n, ln in ((1, p.leaf_d, 14, 58), (2, p.leaf, 13, 50), (3, p.leaf_l, 6, 34)):
        d = ""
        for i in range(n):
            a = -118 + 236 * i / (n - 1) + rng(-6, 6)
            r = ln * k * rng(0.86, 1.05)
            ex = CX + r * 0.86 * math.sin(math.radians(a))
            ey = y0 + r * 0.72 - r * 0.42 * math.cos(math.radians(a))
            mx, my = polar(CX, y0, a * 0.62, r * 0.72)
            d += f"M{K.P(CX, y0)}Q{K.P(mx, my)} {K.P(ex, ey)}"
        out.line(color, d, 1.7, z=z)
    if young:
        return
    sub = Ink()
    if stage == "flor":
        _spike(sub, p, CX + 1, y0 - 12, 30, 4)
        sub.line(p.leaf_l, f"M{CX} {y0:.0f}l1-14", 1.8)
    else:
        sub.line(p.fr, f"M{CX} {y0:.0f}l3-34m-2 12l-8-8m9 1l8-7m-10 16l-9-5", 1.7)
    out.group(cls, sub, z=4)


def _paddle(sp, f, p, stage, out, cls, rng):
    """Giant bird of paradise: a flat fan of banana-like leaves."""
    young = stage == "crecimiento"
    k = 0.62 if young else 1.0
    fan = (-44, -26, -9, 10, 27, 45) if not young else (-34, -8, 20)
    stems, specs = "", []
    for i, a in enumerate(fan):
        sl = (48 + 8 * (i % 2)) * k
        x, y = polar(CX, SY, a * 0.62, sl)
        stems += f"M{CX} {SY}Q{K.P(CX + a * 0.05, SY - sl * 0.6)} {K.P(x, y)}"
        specs.append((x, y, a * 0.92, 46 * k, 12 * k))
    out.line(p.leaf_l, stems, 3.6 * k + 0.6)
    out.z = 1
    K.leaves(out, p.leaf, p.leaf_d, specs, "round")
    ribs = "".join(f"M{K.P(x, y)}L{K.P(*polar(x, y, a, ln * 0.94))}" for x, y, a, ln, _w in specs)
    out.line(p.leaf_l, ribs, 1.3)
    cuts = ""
    for x, y, a, _ln, w in specs:  # torn by the wind along the veins
        for t, s in ((0.42, 1), (0.6, -1), (0.76, 1)):
            bx, by = polar(x, y, a, 46 * k * t)
            cuts += f"M{K.P(*polar(bx, by, a + s * 64, w * 0.4))}L{K.P(*polar(bx, by, a + s * 64, w * 1.05))}"
    out.line(p.leaf_b, cuts, 1.2)
    out.z = 0
    if young:
        return
    sub = Ink()
    x, y = CX + 3, SY - 44
    K.leaves(sub, "#3A4668", None, [(x, y, 78, 26, 4), (x - 2, y + 8, -80, 22, 3.6)], "ovate")
    if stage == "flor":
        K.leaves(sub, p.fl, p.fl_d, [(x + 5, y - 1, a, 17, 2.6) for a in (8, 30, 52)], "petal")
        K.leaves(sub, p.fl, p.fl_d, [(x - 7, y + 7, a, 14, 2.3) for a in (-10, -34)], "petal")
    else:
        sub.dots(p.fr, [(x + 9, y - 4), (x + 15, y - 3), (x - 10, y + 4)], 3)
    out.group(cls, sub, z=3)


def _split_leaf(ink, color, dark, x, y, ang, r):
    """One monstera leaf: a broad heart with deep notches at the edge."""
    pts = [(x, y)]
    half = []
    for s in (1, -1):
        side = []
        for deg, rad in (
            (128, 0.7),
            (100, 0.96),
            (90, 0.66),
            (72, 1.0),
            (62, 0.68),
            (42, 1.06),
            (33, 0.76),
            (15, 1.12),
        ):
            side.append(polar(x, y, ang + s * deg, r * rad))
        if s == 1:
            pts += [*side, polar(x, y, ang, r * 1.18)]
            half = [(x, y), *side, polar(x, y, ang, r * 1.18)]
        else:
            pts += side[::-1]
    ink.fill(color, K.poly_d(pts))
    ink.fill(dark, K.poly_d(half))


def _monstera(sp, f, p, stage, out, cls, rng):
    """Swiss cheese plant: few big heart leaves cut to the rib."""
    young = stage == "crecimiento"
    leaves = (
        ((-26, 30, -40, 18), (24, 34, 40, 18), (0, 50, 4, 19))
        if young
        else (
            (-36, 32, -64, 20),
            (37, 36, 62, 20),
            (-27, 66, -38, 22),
            (28, 70, 36, 22),
            (0, 48, 6, 20),
        )
    )
    d = "".join(
        f"M{CX} {SY}Q{K.P(CX + dx * 0.3, SY - h * 0.9)} {K.P(CX + dx, SY - h)}"
        for dx, h, *_ in leaves
    )
    out.line(p.stem, d, 2.6)
    for i, (dx, h, a, r) in enumerate(leaves):
        out.z = 1 + i * 0.1
        c = p.leaf if i % 2 else tint(p.leaf, 0.08)
        _split_leaf(out, c, p.leaf_d, CX + dx, SY - h, a, r)
        out.line(p.leaf_l, f"M{K.P(CX + dx, SY - h)}L{K.P(*polar(CX + dx, SY - h, a, r))}", 1.1)
    out.z = 0
    if young:
        return
    sub = Ink()
    if stage == "flor":  # the newest leaf still rolled up, and a cream spathe
        _split_leaf(sub, tint(p.leaf, 0.36), tint(p.leaf, 0.2), CX + 3, SY - 88, 10, 15)
        sub.line(p.stem, f"M{CX} {SY - 40}L{CX + 3} {SY - 88}", 2)
        K.leaf(sub, p.fl, p.fl_d, CX - 9, SY - 16, -20, 20, 6, "round")
    else:
        _split_leaf(sub, p.leaf, p.leaf_d, CX + 2, SY - 90, 4, 21)
        sub.line(p.stem, f"M{CX} {SY - 40}L{CX + 2} {SY - 90}", 2.4)
        sub.line(p.fr, f"M{CX - 9} {SY - 16}l-6-17", 6)
    out.group(cls, sub, z=3)


def _spruce(sp, f, p, stage, out, cls, rng):
    """Blue spruce: stiff blue tiers in a perfect cone."""
    young = stage == "crecimiento"
    h, w, rows = (54, 10, 4) if young else (112, 40, 9)
    out.fill(WOOD, K.taper([(CX, SY), (CX, SY - h * 0.9)], 5 if not young else 3, 1))
    for i in range(rows):
        t = i / rows
        y = SY - 9 - (h - 12) * t
        half = w * (1 - t) + 3
        out.z = 1 + i * 0.1
        dark = [
            (CX, y + 2, s * (106 - j * 13), half * (1 - j * 0.1), 4.4)
            for s in (-1, 1)
            for j in (0, 1)
        ]
        K.leaves(out, p.leaf_d, None, dark, "ovate")
        lit = [
            (CX, y - 1, s * (98 - j * 24), half * (0.94 - j * 0.24), 3.4)
            for s in (-1, 1)
            for j in (0, 1, 2)
        ]
        K.leaves(out, p.leaf, None, lit, "ovate")
    out.z = 3
    K.leaves(out, p.leaf, p.leaf_d, [(CX, SY - h + 6, 0, 15, 3)])
    out.z = 0
    if young:
        return
    sub = Ink()
    spots = [
        (CX + s * (w * (1 - t) - 3), SY - 13 - (h - 12) * t)
        for t, s in ((0.1, -1), (0.2, 1), (0.36, -1), (0.46, 1), (0.6, -1), (0.7, 1), (0.02, 1))
    ]
    if stage == "flor":  # soft pale-blue spring tips
        tip = tint(p.leaf, 0.5)
        K.leaves(sub, tip, None, [(x, y, 100 if x > CX else -100, 8, 2.6) for x, y in spots])
        K.leaves(
            sub, tip, None, [(CX, y - 4, a, 9, 2.4) for _x, y in spots[::2] for a in (-40, 40)]
        )
    else:
        K.leaves(sub, p.fr, p.fr_d, [(x, y - 1, 180, 12, 3.2) for x, y in spots], "round")
    out.group(cls, sub, z=4)


def _horned(sp, f, p, stage, out, cls, rng):
    """Cow's horn euphorbia: pinched winged stems edged with long spines."""
    young = stage == "crecimiento"
    arms = ((0, 3, 60),) if young else ((0, 5, 96), (-1, 4, 70), (1, 4, 78))
    spines, tops = "", []
    for s, n, h in arms:
        step = h / n
        for j in range(n):
            t = (j + 0.5) / n
            x = CX + s * (12 + 16 * min(1, t * 1.5)) + (0 if s else 2 * (j % 2))
            y = SY - 3 - step * (j + 0.5)
            r = step * 0.62
            out.fill(
                p.leaf_d,
                K.poly_d(
                    [
                        (x - r * 0.35, y + r),
                        (x - r * 1.05, y - r * 0.2),
                        (x - r * 0.4, y - r),
                        (x + r * 0.4, y - r),
                        (x + r * 1.05, y - r * 0.2),
                        (x + r * 0.35, y + r),
                    ]
                ),
            )
            out.fill(
                p.leaf,
                K.poly_d(
                    [
                        (x - r * 0.2, y + r),
                        (x - r * 0.72, y - r * 0.2),
                        (x - r * 0.22, y - r),
                        (x + r * 0.12, y - r),
                        (x + r * 0.12, y + r),
                    ]
                ),
                z=1,
            )
            for e in (-1, 1):
                for yy in (-0.4, 0.1):
                    spines += f"M{K.P(x + e * r * 0.98, y + r * yy)}l{K.nums(e * 5.4, -3 if yy < 0 else 2)}"
        tops.append((x, SY - h - 2))
    if not young:
        out.line(
            p.leaf_d,
            f"M{CX} {SY - 8}Q{CX - 20} {SY - 6} {CX - 20} {SY - 14}M{CX} {SY - 8}Q{CX + 20} {SY - 6} {CX + 20} {SY - 14}",
            8,
            z=-1,
        )
    out.line("#C9B79A", spines, 1.1, z=2)
    if young:
        return
    sub = Ink()
    pts = [(x + d, y + abs(d) * 0.4) for x, y in tops for d in (-5, 0, 5)]
    if stage == "flor":
        sub.dots(p.fl_d, [(x, y + 0.8) for x, y in pts], 2.5)
        sub.dots(p.fl, pts, 2.1)
    else:
        sub.dots(p.fr_d, pts, 2.9)
        sub.dots(p.fr, [(x - 0.5, y - 0.6) for x, y in pts], 2.3)
    out.group(cls, sub, z=3)


def _mimosa(sp, f, p, stage, out, cls, rng):
    """Sensitive plant: feather leaves on thin red stems, pink powder puffs."""
    sc = 0.62 if stage == "crecimiento" else 1.0
    canes = [
        (a, ln * sc) for a, ln in ((-54, 44), (-32, 58), (-11, 68), (12, 64), (33, 56), (56, 42))
    ]
    out.line("#A2604C", "".join(f"M{CX} {SY}L{K.P(*polar(CX, SY, a, ln))}" for a, ln in canes), 1.7)
    ends = []
    for k, (a, ln) in enumerate(canes):
        for j, t in enumerate((0.55, 1.0)):
            x, y = polar(CX, SY, a, ln * t)
            s = 1 if (j + k) % 2 else -1
            for da in (s * 40, s * 78):
                c = p.leaf if j else p.leaf_d
                K.frond(out, c, x, y, a + da, 20 * (0.7 + 0.3 * sc), w=2.2, pinnae=4, spread=0.3)
        ends.append(polar(CX, SY, a, ln * 0.86))
    if stage == "crecimiento":
        return
    sub = Ink()
    for i, (x, y) in enumerate(ends):
        y -= 9
        if stage == "flor":
            K.needles(sub, p.fl, [(x, y, j * 30, 6.4) for j in range(12)], 1.2)
            sub.dots(p.fl_d, [(x, y)], 2.4)
        elif i % 2:
            K.leaves(sub, p.fr, p.fr_d, [(x, y, a, 11, 2) for a in (-40, 0, 40)])
    out.group(cls, sub, z=3)


BUILDS = {
    "bush": _bush,
    "mound": _mound,
    "blades": _blades,
    "creep": _creep,
    "indoor": _indoor,
    "palm": _palm,
    "ponytail": _ponytail,
    "paddle": _paddle,
    "monstera": _monstera,
    "spruce": _spruce,
    "horned": _horned,
    "mimosa": _mimosa,
}

# One row per plant: its build and the parts that make it that plant. Angles
# in degrees, lengths in canvas units (the canvas is 120 x 150).
FORMS = {
    # shrubs
    "searsia-crenata": dict(build="bush", h=84, canes=8, spread=100, leaf=(9, 4.6), nodes=4, open=38, prof="round", mass=True, head="cluster", r=4, seed="berry"),
    "coprosma-repens": dict(build="bush", h=80, canes=8, spread=92, leaf=(11.5, 6.2), nodes=4, prof="round", mass=True, seed="berry", new="#C77A45"),
    "hypericum-calycinum": dict(build="bush", h=52, **{"from": 0.45}, canes=8, spread=112, leaf=(12, 4.6), nodes=4, open=62, stem="#B4624A", head="five", r=8.4, seed="dry", stagger=True),
    "nerium-oleander": dict(build="bush", h=100, canes=7, spread=66, leaf=(25, 3.4), nodes=4, open=30, prof="lanceolate", head="five", r=9, seed="pod", lift=2, side=True),
    "pittosporum-tobira": dict(build="bush", h=66, canes=8, spread=116, leaf=(15, 5), nodes=4, open=42, prof="round", mass=True, head="cluster", r=6.5, seed="berry"),
    "gardenia-jasminoides": dict(build="bush", h=74, canes=6, spread=92, leaf=(18, 6.4), nodes=3, mass=True, head="double", r=9.4, seed="berry", side=True),
    "hebe-speciosa": dict(build="bush", h=64, canes=8, spread=104, leaf=(14, 4.8), nodes=4, open=52, head="spike", r=20, seed="spike", every=1),
    "euryops-chrysanthemoides": dict(build="bush", h=66, canes=7, spread=104, leaf=(13, 4.6), nodes=4, open=36, teeth=2, mass=True, head="daisy", r=10, lift=16, seed="fluff"),
    "buddleja-madagascariensis": dict(build="bush", h=86, canes=7, spread=84, leaf=(18, 5), nodes=4, open=48, sw=2.4, head="spike", r=24, seed="berry"),
    "euphorbia-pulcherrima": dict(build="bush", h=78, canes=5, spread=70, leaf=(21, 7.6), nodes=3, open=62, head="bracts", r=17, stagger=True, seed="dry"),
    "salvia-greggii": dict(build="bush", h=78, canes=7, spread=82, leaf=(10.5, 3.4), nodes=4, open=48, head="tubes", r=15, seed="spike", stem=WOOD_L),
    # tall perennials and annuals
    "salvia-guaranitica": dict(build="bush", h=80, canes=6, spread=60, leaf=(17, 6.8), nodes=4, open=62, stem="#4B5A3A", head="tubes", r=25, lift=8, seed="spike"),
    "salvia-splendens": dict(build="bush", h=54, canes=6, spread=64, leaf=(17, 7), nodes=3, open=66, teeth=3, mass=True, head="spike", r=32, seed="spike"),
    "verbena-bonariensis": dict(build="bush", h=100, canes=8, spread=50, leaf=(13, 2), nodes=3, open=58, **{"from": 0.1}, sw=1.5, prof="lanceolate", head="cluster", r=7, seed="dry"),
    "achillea-millefolium": dict(build="bush", h=66, canes=7, spread=76, leaf=(19, 2.6), nodes=3, open=40, teeth=4, **{"from": 0.06}, head="plate", r=9, lift=12, seed="dry", sw=1.5),
    "symphyotrichum-novi-belgii": dict(build="bush", h=82, canes=7, spread=70, leaf=(14, 2.8), nodes=4, open=44, prof="lanceolate", head="daisy", r=8, seed="fluff", side=True),
    "xerochrysum-bracteatum": dict(build="bush", h=74, canes=6, spread=60, leaf=(17, 3), nodes=4, open=46, prof="lanceolate", head="double", r=8, seed="fluff", stagger=True),
    "tagetes-patula": dict(build="bush", h=46, canes=7, spread=108, leaf=(14, 4), nodes=3, open=50, teeth=3, head="double", r=7.6, seed="pod", stagger=True),
    "coleus-scutellarioides": dict(build="bush", h=66, canes=6, spread=92, leaf=(20, 9), nodes=3, open=60, teeth=3, edge="#A9CF4A", new="#C9DD6A"),
    "iresine-herbstii": dict(build="bush", h=66, canes=7, spread=86, leaf=(16, 6.8), nodes=4, open=66, prof="round", heart="#EFE58A", stem="#D2567C", new="#F2EDA6"),
    "impatiens-hawkeri": dict(build="bush", h=46, canes=7, spread=110, leaf=(16, 5), nodes=3, open=48, teeth=2, stem="#A8545A", mass=True, head="five", r=8, seed="pod", side=True),
    "begonia-x-benariensis": dict(build="bush", h=62, canes=6, spread=96, leaf=(20, 9), nodes=3, open=62, prof="heart", stem="#B4524A", head="drop", r=13, lift=10, seed="pod", side=True),
    # mounds
    "begonia-x-semperflorens-cultorum": dict(build="mound", w=34, h=34, n=24, leaf=(14, 7.4), prof="round", head="five", r=6.4, blooms=11, lift=4, seed="pod"),
    "pelargonium-x-hortorum": dict(build="mound", w=40, h=44, n=17, leaf=(17, 11), prof="heart", heart="#7C5A34", head="cluster", r=11, blooms=5, lift=24, seed="pod"),
    "stachys-byzantina": dict(build="mound", w=44, h=26, n=20, leaf=(22, 6.8), prof="ovate", head="spike", r=26, blooms=4, lift=14, seed="spike"),
    "jacobaea-maritima": dict(build="mound", w=42, h=40, n=18, leaf=(25, 8), prof="ovate", teeth=3, head="daisy", r=6.5, blooms=6, lift=16, seed="fluff"),
    "dianthus-caryophyllus": dict(build="mound", w=30, h=41, n=30, leaf=(21, 2.2), prof="lanceolate", head="double", r=7.6, blooms=7, lift=16, seed="pod"),
    "lobularia-maritima": dict(build="mound", w=46, h=26, n=30, leaf=(10, 2.8), prof="lanceolate", head="cluster", r=7, blooms=13, lift=4, seed="dry"),
    "gazania-rigens": dict(build="blades", n=16, h=38, w=2.6, spread=160, arch=0.1, prof="lanceolate", head="daisy", r=13, stalks=((-38, 44), (-13, 58), (14, 50), (40, 46)), seed="fluff"),
    "arctotis-x-hybrida": dict(build="mound", w=44, h=26, n=18, leaf=(23, 5), prof="lanceolate", teeth=4, head="daisy", r=13, blooms=5, lift=28, seed="fluff"),
    "dimorphotheca-ecklonis": dict(build="mound", w=42, h=34, n=30, leaf=(13, 3.8), prof="ovate", teeth=2, head="daisy", r=11, blooms=7, lift=14, seed="dry"),
    "ajuga-reptans": dict(build="mound", w=48, h=14, n=22, leaf=(17, 7), prof="round", head="spike", r=24, blooms=6, lift=8, seed="spike"),
    "farfugium-japonicum": dict(build="mound", w=42, h=46, n=11, leaf=(26, 18), prof="heart", heart="#6FA35C", head="daisy", r=8, blooms=5, lift=26, seed="fluff"),
    "kalanchoe-blossfeldiana": dict(build="mound", w=31, h=26, n=16, leaf=(17, 8.6), prof="round", teeth=3, head="cluster", r=9.5, blooms=7, lift=18, seed="dry"),
    # creepers and climbers
    "petunia-x-hybrida": dict(build="creep", leaf=(11, 4.4), rise=16, head="trumpet", r=9.5, lift=6, seed="pod"),
    "lantana-montevidensis": dict(build="creep", leaf=(12, 6), rise=18, teeth=2, stem=WOOD, head="cluster", r=7, lift=9, seed="berry"),
    "phyla-nodiflora": dict(build="creep", leaf=(9.5, 3.6), rise=11, nodes=6, head="cluster", r=3.8, lift=9, seed="dry"),
    "dichondra-repens": dict(build="creep", leaf=(10.5, 7.6), rise=10, nodes=5, petiole=5, prof="heart", new="#B5D77A"),
    "hedera-helix": dict(build="creep", leaf=(12.5, 6.6), rise=22, nodes=4, lobes=5, stem=WOOD_D, seed="berry", new="#8FB86A"),
    "pelargonium-peltatum": dict(build="creep", leaf=(10.5, 6), rise=20, nodes=4, lobes=5, head="cluster", r=8.5, lift=16, seed="pod", blooms=6),
    "ipomoea-batatas": dict(build="creep", leaf=(18, 11), rise=18, nodes=5, petiole=6, prof="heart", new="#E4EE8C"),
    "epipremnum-aureum": dict(build="creep", leaf=(20, 11), rise=26, nodes=4, petiole=5, prof="heart", heart="#D9DE7C", new="#C6DE7A"),
    "drosanthemum-floribundum": dict(build="creep", leaf=(9.5, 3), rise=17, nodes=6, prof="lanceolate", stem="#A8806A", head="daisy", eye="#F6E7A8", r=7, lift=5, seed="dry"),
    "phedimus-spurius": dict(build="creep", leaf=(10.5, 7.6), rise=14, nodes=4, prof="round", stem="#A84A50", edge="#C2505A", head="cluster", r=6, lift=8, seed="dry"),
    "oxalis-triangularis": dict(build="creep", leaf=(14, 9), rise=26, nodes=3, petiole=9, clover=True, stem="#A8587C", head="five", r=6, lift=11, seed="pod", blooms=6),
    "selaginella-kraussiana": dict(build="creep", leaf=(12, 4), rise=15, nodes=6, teeth=2, prof="lanceolate", new="#C4E07A"),
    # blades
    "chlorophytum-comosum": dict(build="blades", n=15, h=52, w=3.4, spread=150, arch=0.12, stripe="#F1F3DC", runners=True),
    "zephyranthes-candida": dict(build="blades", n=17, h=50, w=1.7, spread=110, arch=0.14, head="crocus", r=14, stalks=((-34, 44), (-12, 56), (12, 50), (32, 42)), seed="pod"),
    "cymbidium-sp": dict(build="blades", n=13, h=72, w=2.8, spread=146, arch=0.22, head="orchid", r=9.5, stalks=((-20, 80), (24, 74)), along=5, seed="pod"),
    "beschorneria-yuccoides": dict(build="blades", n=13, h=50, w=5, spread=164, arch=0.06, prof="lanceolate", head="drop", r=8, stalks=((12, 104),), along=6, stalk="#C2405A", sw=3, seed="berry"),
    "aloe-vera": dict(build="blades", n=11, h=52, w=5.4, spread=128, arch=-0.08, prof="lanceolate", spots=True, head="spike", r=30, stalks=((4, 72),), sw=2.2, seed="spike"),
    "dracaena-trifasciata": dict(build="blades", n=7, h=92, w=8, spread=40, low=1.1, arch=0.05, edge="#D8CF62", bands="#2F5A40", new="#A9C07A"),
    "asparagus-aethiopicus": dict(build="ferny", seed="berry"),
    # indoor trees
    "ficus-altissima": dict(build="indoor", h=106, nodes=9, leaf=(25, 9), limb=11, fan=(-20, 34), heart="#C9D65A", trunk=4, bare=0.34, new="#DDE67C"),
    "ficus-lyrata": dict(build="indoor", h=108, nodes=9, leaf=(31, 12), limb=5, open=58, prof="petal", bare=0.3, trunk=4, veins="#C6D59A"),
    "ficus-benjamina": dict(build="indoor", h=106, nodes=12, leaf=(13.5, 5), limb=24, fan=(-70, -20, 30, 80), droop=22, weep=True, edge="#EFF0D6", bare=0.38, trunk=5, new="#F5F5E2"),
    "pachira-aquatica": dict(build="indoor", h=104, nodes=7, leaf=(21, 4.6), limb=17, open=70, fan=(-76, -38, 0, 38, 76), braid=True, bare=0.5, tip=(-60, -20, 20, 60)),
    # their own skeleton
    "archontophoenix-cunninghamiana": dict(build="palm"),
    "phoenix-roebelenii": dict(build="palm", h=44, shag="#8A6038", reach=1.16),
    "curio-articulatus": dict(build="clubs"),
    "beaucarnea-recurvata": dict(build="ponytail"),
    "strelitzia-nicolai": dict(build="paddle"),
    "monstera-deliciosa": dict(build="monstera"),
    "picea-pungens": dict(build="spruce"),
    "euphorbia-grandicornis": dict(build="horned"),
    "mimosa-pudica": dict(build="mimosa"),
}  # fmt: skip


def _ferny(sp, f, p, stage, out, cls, rng):
    """Asparagus fern: arching wands of needle-fine green."""
    sc = 0.6 if stage == "crecimiento" else 1.0
    wands = ((-78, 60), (-52, 70), (-26, 74), (0, 70), (26, 76), (54, 70), (80, 58))
    d, low, top, spots = "", [], [], []
    for k, (a, ln) in enumerate(wands):
        ln *= sc
        p0, p1 = (CX, SY), polar(CX, SY, a * 0.5, ln * 0.8)
        p3 = (
            CX + ln * 0.8 * math.sin(math.radians(a)),
            SY - ln * 0.95 * math.cos(math.radians(a * 0.86)),
        )
        d += f"M{K.P(*p0)}Q{K.P(*p1)} {K.P(*p3)}"
        for j in range(1, 11):
            t = 0.1 + j * 0.09
            x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p3[0]
            y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p3[1]
            for s in (-52, 0, 52):
                (top if k % 2 else low).append(
                    (x, y, a * t + s + rng(-9, 9), 8.4 * (0.75 + 0.25 * sc))
                )
            if j in (4, 7, 9):
                spots.append((x + 2, y + 1))
    out.line(p.stem, d, 1.5)
    K.needles(out, p.leaf_d, low, 1.5)
    K.needles(out, p.leaf, top, 1.5)
    if stage == "crecimiento":
        return
    sub = Ink()
    if stage == "flor":
        sub.dots(p.fl, [(x + dx, y + dy) for x, y in spots for dx, dy in ((0, 0), (2.4, 1.6))], 1.4)
    else:
        sub.dots(p.fr_d, [(x + 0.5, y + 0.7) for x, y in spots], 2.6)
        sub.dots(p.fr, spots, 2.2)
    out.group(cls, sub, z=3)


BUILDS["ferny"] = _ferny


def _clubs(sp, f, p, stage, out, cls, rng):
    """Candle plant: upright chains of swollen joints, pinched where they
    meet, with a tuft of small leaves on top."""
    young = stage == "crecimiento"
    arms = ((0, 2, 0),) if young else ((-1, 3, -5), (1, 3, 6), (0, 4, 0), (-2, 2, -9), (2, 2, 10))
    tops = []
    for k, (side, n, lean) in enumerate(arms):
        x, y = CX + side * 13, SY - 1
        necks, joints, lights = f"M{K.P(x, y)}", "", ""
        for j in range(n):
            ln, a = 25 - j * 1.6, lean + rng(-5, 5)
            (ax, ay), (bx, by) = polar(x, y, a, ln * 0.3), polar(x, y, a, ln * 0.7)
            joints += f"M{K.P(ax, ay)}L{K.P(bx, by)}"
            lights += f"M{K.P(ax - 1.4, ay)}L{K.P(bx - 1.4, by)}"
            x, y = polar(x, y, a, ln)
            necks += f"L{K.P(x, y)}"
        out.line(p.leaf_d, necks, 5.4, z=k * 0.1)
        out.line(p.leaf_d, joints, 11, z=k * 0.1 + 0.02)
        out.line(p.leaf, lights, 7.6, z=k * 0.1 + 0.04)
        tops.append((x, y))
    tuft = [(x, y + 2, a, 10, 2.8) for x, y in tops for a in (-58, -20, 20, 58)]
    K.leaves(out, "#6F9A5C", None, tuft, "lanceolate")
    if young:
        return
    sub = Ink()
    ends = [(x + 1, y - 13) for x, y in tops[:3]]
    sub.line(p.stem, "".join(f"M{K.P(x - 1, y + 13)}L{K.P(x, y)}" for x, y in ends), 1.3)
    for x, y in ends:
        if stage == "flor":
            _cluster(sub, p, x, y, 5.4, 0)
        else:
            _seeds(sub, p, "fluff", x, y, 7, 0)
    out.group(cls, sub, z=3)


BUILDS["clubs"] = _clubs


def _draw(sp, p, stage, out, cls, rng):
    f = FORMS[sp.key]
    BUILDS[f["build"]](sp, f, p, stage, out, cls, rng)


DRAW_KEY_VIVERO = dict.fromkeys(FORMS, _draw)
