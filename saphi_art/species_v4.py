"""Bodies for the demo-v4 catalog: the common Mendoza trees, potato,
blueberry and the grapevine.

Same canvas and stage grammar as ``archetypes`` (viewBox 120x150, soil at
SY). The thirteen trees share one parametric drawer, but each species
gets its own form (``TREES``): a walnut is a tall dome, a jacaranda a
flat violet umbrella, a fig a low multi-stem mound with big lobed leaves,
the stone fruits open vases covered in blossom. The sapling (crecimiento)
is a staked whip with a few true leaves, never the adult shrunk.
``species_ar.DRAW_KEY`` picks these drawers up from ``DRAW_KEY_V4``.
"""

import math

from saphi_art import ink as K
from saphi_art.archetypes import CX, SY, _ball, _stake, _star
from saphi_art.ink import WOOD, WOOD_D, WOOD_L, Ink, mix, polar, shade, tint

# form: dome | oval | umbrella | vase | clumps. top = crown center height
# above the soil; rw/rh = crown half axes; stems = trunks from the ground;
# bark: plain | mottled | gnarled; bloom: none | catkin | dots | cover |
# blossom | trumpet; fruit: ball | berry | keys | hang | small | disc |
# cluster | pear | crowned; leaf: the rim/sapling leaf profile.
TREES = {
    "juglans-regia": {
        "form": "dome",
        "top": 80,
        "rw": 46,
        "rh": 34,
        "trunk": 9,
        "bloom": "catkin",
        "fruit": "ball",
        "fr_r": 3.4,
        "n_fr": 11,
        "leaf": "ovate",
    },
    "morus-alba": {
        "form": "dome",
        "top": 60,
        "rw": 52,
        "rh": 26,
        "trunk": 10,
        "lean": -5,
        "bloom": "none",
        "fruit": "berry",
        "fr_r": 2.2,
        "n_fr": 16,
        "leaf": "ovate-serrate",
    },
    "fraxinus-excelsior": {
        "form": "oval",
        "top": 84,
        "rw": 28,
        "rh": 44,
        "trunk": 6,
        "bloom": "none",
        "fruit": "keys",
        "fr_r": 2,
        "n_fr": 10,
        "leaf": "lanceolate",
    },
    "platanus-x-hispanica": {
        "form": "oval",
        "top": 88,
        "rw": 42,
        "rh": 40,
        "trunk": 8,
        "bark": "mottled",
        "bloom": "none",
        "fruit": "hang",
        "fr_r": 3,
        "n_fr": 8,
        "leaf": "lobed",
    },
    "olea-europaea": {
        "form": "clumps",
        "top": 64,
        "rw": 42,
        "rh": 26,
        "trunk": 12,
        "bark": "gnarled",
        "bloom": "dots",
        "fruit": "small",
        "fr_r": 1.9,
        "n_fr": 18,
        "leaf": "lanceolate",
    },
    "jacaranda-mimosifolia": {
        "form": "umbrella",
        "top": 84,
        "rw": 54,
        "rh": 20,
        "trunk": 6,
        "fork": True,
        "bloom": "cover",
        "fruit": "disc",
        "fr_r": 2.8,
        "n_fr": 9,
        "leaf": "pinnate",
    },
    "melia-azedarach": {
        "form": "umbrella",
        "top": 66,
        "rw": 44,
        "rh": 28,
        "trunk": 8,
        "bloom": "dots",
        "fruit": "cluster",
        "fr_r": 2.4,
        "n_fr": 14,
        "leaf": "pinnate",
    },
    "ficus-carica": {
        "form": "dome",
        "top": 50,
        "rw": 44,
        "rh": 28,
        "trunk": 5,
        "stems": 3,
        "bloom": "none",
        "fruit": "pear",
        "fr_r": 3.4,
        "n_fr": 9,
        "leaf": "lobed",
    },
    "punica-granatum": {
        "form": "oval",
        "top": 58,
        "rw": 24,
        "rh": 36,
        "trunk": 3.5,
        "stems": 4,
        "bloom": "trumpet",
        "fruit": "crowned",
        "fr_r": 4.6,
        "n_fr": 6,
        "leaf": "lanceolate",
    },
    "prunus-armeniaca": {
        "form": "vase",
        "top": 60,
        "rw": 42,
        "rh": 28,
        "trunk": 8,
        "bloom": "blossom",
        "fruit": "ball",
        "fr_r": 3.4,
        "n_fr": 12,
        "leaf": "ovate",
    },
    "prunus-persica": {
        "form": "vase",
        "top": 52,
        "rw": 34,
        "rh": 24,
        "trunk": 7,
        "bloom": "blossom",
        "fruit": "ball",
        "fr_r": 4,
        "n_fr": 9,
        "leaf": "lanceolate",
    },
    "prunus-domestica": {
        "form": "dome",
        "top": 64,
        "rw": 34,
        "rh": 32,
        "trunk": 7,
        "bloom": "blossom",
        "fruit": "ball",
        "fr_r": 3,
        "n_fr": 13,
        "leaf": "ovate",
    },
    "cydonia-oblonga": {
        "form": "umbrella",
        "top": 48,
        "rw": 42,
        "rh": 22,
        "trunk": 6,
        "stems": 2,
        "bloom": "blossom",
        "fruit": "pear",
        "fr_r": 4.4,
        "n_fr": 7,
        "leaf": "round",
    },
}


def _lumps(cx, cy, rw, rh, rng, k=0.78, r0=None, n=None):
    """Crown disks packed in an ellipse (sunflower spiral), big at the core."""
    r0 = r0 or min(rw, rh) * 0.5
    n = n or min(13, max(8, int(rw * rh / 110)))
    out = []
    for i in range(n):
        a = i * 2.39996 + rng(-0.12, 0.12)
        t = math.sqrt((i + 0.5) / n)
        out.append(
            # two radius sizes only: Ink merges equal-radius disks into one path
            (
                cx + rw * k * t * math.cos(a),
                cy + rh * k * t * math.sin(a),
                r0 * (1.1 if t < 0.6 else 0.86),
            )
        )
    return out


def _crown_lumps(f, cy, rng):
    rw, rh = f["rw"], f["rh"]
    if f["form"] == "vase":  # open center: three sub-crowns on scaffold limbs
        subs = [(CX - rw * 0.56, cy + 2), (CX + rw * 0.56, cy + 1), (CX, cy - rh * 0.42)]
        return [lump for x, y in subs for lump in _lumps(x, y, rw * 0.46, rh * 0.62, rng)[:6]]
    if f["form"] == "clumps":  # olive: separate grey clouds on a gnarled frame
        subs = [
            (CX - rw * 0.55, cy + 4, 0.5),
            (CX + rw * 0.5, cy + 1, 0.52),
            (CX - 4, cy - rh * 0.5, 0.56),
            (CX + rw * 0.12, cy + 8, 0.36),
        ]
        return [
            lump
            for x, y, s in subs
            for lump in _lumps(x, y, rw * s, rh * s * 1.2, rng, r0=rh * 0.34)[:5]
        ]
    if f["form"] == "umbrella":  # flat top, flat-ish underside
        return _lumps(CX, cy, rw, rh, rng, k=0.8, r0=rh * 0.62, n=14)
    return _lumps(CX, cy, rw, rh, rng)


def _trunks(f, p, out, cy, rng):
    """Trunk(s) from the soil into the crown, plus scaffold limbs."""
    base_w, stems = f["trunk"], f.get("stems", 1)
    lean = f.get("lean", 0)
    join = cy + f["rh"] * 0.35
    if stems > 1:  # multi-stem: fig, pomegranate, quince
        for i in range(stems):
            a = (i - (stems - 1) / 2) / max(1, (stems - 1) / 2)
            out.fill(
                WOOD,
                K.taper(
                    K.curve_pts(
                        (CX + a * 3, SY),
                        (CX + a * 5, SY - 14),
                        (CX + a * 14, join + 12),
                        (CX + a * f["rw"] * 0.5, join - 4),
                        6,
                    ),
                    base_w,
                    base_w * 0.45,
                ),
            )
        return
    if f.get("bark") == "gnarled":  # olive: thick twisting trunk
        tr = K.curve_pts((CX + 3, SY), (CX - 12, SY - 18), (CX + 12, join + 14), (CX - 2, join), 8)
    else:
        tr = [(CX, SY), (CX + lean * 0.4, SY - (SY - join) * 0.5), (CX + lean, join)]
    out.fill(WOOD, K.taper(tr, base_w, base_w * 0.5))
    top = tr[-1]
    if f["form"] == "vase" or f.get("fork"):
        ends = [(-f["rw"] * 0.55, cy + 4), (f["rw"] * 0.55, cy + 2), (0, cy - f["rh"] * 0.35)]
    else:
        ends = [(-f["rw"] * 0.35, cy), (f["rw"] * 0.35, cy - 2)]
    for dx, y in ends:
        out.fill(
            WOOD, K.taper([top, (top[0] + dx * 0.5, (top[1] + y) / 2), (CX + dx, y)], 3.2, 1.2)
        )
    if f.get("bark") == "mottled":  # plane tree: camouflage patches
        patches = [
            (CX + (i % 2 - 0.5) * base_w * 0.35, SY - 8 - i * (SY - join) / 4.6) for i in range(4)
        ]
        out.dots(mix(WOOD_L, "#D8D0A0", 0.5), patches, base_w * 0.22)
    else:
        out.fill(WOOD_D, K.taper([(CX - 1, SY - 4), (CX - 1, (SY + join) / 2)], 1.4, 0.8))


def _spots(f, cy, n, rng, below=0.0):
    """Points spread over the crown face (flowers, fruit)."""
    pts = []
    for i in range(n):
        a = i * 2.39996 + rng(-0.3, 0.3)
        t = math.sqrt((i + 0.6) / n) * 0.86
        pts.append(
            (CX + f["rw"] * t * math.cos(a), cy + f["rh"] * t * math.sin(a) + below * f["rh"])
        )
    return pts


def _bloom(f, p, heads, cy, rng):
    kind = f["bloom"]
    if kind == "none":  # no showy flowers: a flush of pale new shoots on top
        pts = [pt for pt in _spots(f, cy, 26, rng) if pt[1] < cy + 2]
        heads.dots(p.leaf_l, pts, 2.2)
    elif kind == "catkin":  # walnut: hanging green-yellow catkins
        d = "".join(f"M{K.P(x, y)}q1 4 0 8" for x, y in _spots(f, cy, 12, rng, 0.1))
        heads.line(p.fl, d, 1.8)
    elif kind == "dots":  # olive, chinaberry: small clustered flowers
        pts = _spots(f, cy, 22, rng)
        heads.dots(p.fl_d, [(x + 0.4, y + 0.5) for x, y in pts], 1.8)
        heads.dots(p.fl, pts, 1.5)
    elif kind == "cover":  # jacaranda: the crown turns violet
        pts = _spots(f, cy - 2, 34, rng)
        heads.dots(p.fl_d, [(x + 0.6, y + 0.8) for x, y in pts], 4.2)
        heads.dots(p.fl, pts, 3.6)
        heads.dots(p.fl_l, [(x - 1, y - 1.2) for x, y in pts[::3]], 1.4)
    elif kind == "blossom":  # stone fruit and quince: five-petal blossoms
        pts = _spots(f, cy, 22, rng)
        heads.dots(p.fl_d, [(x + 0.5, y + 0.6) for x, y in pts], 2.6)
        heads.dots(p.fl, pts, 2.2)
        heads.dots(mix(p.fl, "#C8A040", 0.6), pts[::2], 0.7)
    elif kind == "trumpet":  # pomegranate: red tubular flowers
        pts = _spots(f, cy, 10, rng)
        heads.line(p.fl_d, "".join(f"M{K.P(x, y)}v4" for x, y in pts), 2.2)
        heads.dots(p.fl, [(x, y + 5) for x, y in pts], 2.6)


def _fruit(f, p, heads, cy, rng):
    kind, r, n = f["fruit"], f["fr_r"], f["n_fr"]
    pts = _spots(f, cy, n, rng, 0.08)
    if kind in ("ball", "berry", "small", "cluster"):
        if kind == "cluster":  # chinaberry: bunches hanging under the crown
            pts = [(x + dx, y + f["rh"] * 0.3 + dy) for x, y in pts[::2] for dx, dy in
                   ((-1.6, 0), (1.6, 0.4), (0, 2.6))]  # fmt: skip
        for x, y in pts:
            _ball(heads, p.fr, p.fr_d, p.fr_l, x, y, r)
    elif kind == "keys":  # ash: bunches of winged seeds
        d = "".join(f"M{K.P(x, y)}l-2 7M{K.P(x, y)}l2 7M{K.P(x, y)}l0 8" for x, y in pts)
        heads.line(p.fr, d, r)
    elif kind == "hang":  # plane: spiky balls on long stalks
        heads.line(p.fr_d, "".join(f"M{K.P(x, y)}v{f['rh'] * 0.4:.0f}" for x, y in pts), 0.7)
        balls = [(x, y + f["rh"] * 0.4) for x, y in pts]
        heads.dots(p.fr_d, [(x + 0.5, y + 0.6) for x, y in balls], r + 0.9)
        heads.dots(p.fr, balls, r)
    elif kind == "disc":  # jacaranda: flat round woody pods
        heads.line(
            p.fr_d, "".join(f"M{K.P(x - r * 0.5, y + 0.6)}h{r:.1f}" for x, y in pts), r * 1.7
        )
        heads.line(p.fr, "".join(f"M{K.P(x - r * 0.5, y)}h{r:.1f}" for x, y in pts), r * 1.4)
    elif kind == "pear":  # fig, quince: pear-shaped fruit
        heads.dots(p.fr_d, [(x + 0.5, y + r * 0.6) for x, y in pts], r)
        heads.dots(p.fr, [(x - 0.2, y + r * 0.45) for x, y in pts], r * 0.86)
        heads.dots(p.fr, [(x, y - r * 0.45) for x, y in pts], r * 0.55)
        heads.dots(p.fr_l, [(x - r * 0.4, y + r * 0.2) for x, y in pts], r * 0.25)
    elif kind == "crowned":  # pomegranate: big red globes with a crown
        for x, y in pts:
            _ball(heads, p.fr, p.fr_d, p.fr_l, x, y, r)
        heads.line(p.fr_d, "".join(f"M{K.P(x - 1.2, y - r)}l1.2-1.6 1.2 1.6" for x, y in pts), 0.9)


def _mass(out, p, lumps, rng):
    """Crown mass lit from the upper left, lean on markup: one shade layer,
    one lit layer nudged up-left, and a few leaf glints on the sunny side."""
    K.blob(out, p.leaf_b, lumps)
    K.blob(out, p.leaf, [(x - r * 0.12, y - r * 0.16, r * 0.84) for x, y, r in lumps])
    lit = sorted(lumps, key=lambda lump: lump[0] + lump[1])[:5]
    K.leaves(
        out,
        p.leaf_l,
        None,
        [(x - r * 0.4, y - r * 0.3, -40 + rng(-15, 15), r * 0.5, r * 0.2) for x, y, r in lit],
    )


def _rim_leaves(f, p, out, cy, rng, lumps):
    """Leaves breaking the crown edge in the species' own shape."""
    shape = f["leaf"]
    specs = []
    for x, y, r in lumps[-6:]:
        ang = math.degrees(math.atan2(x - CX, -(y - cy) * 1.4))
        bx, by = polar(x, y, ang, r * 0.8)
        specs.append((bx, by, ang + rng(-25, 25)))
    if shape == "lobed":
        d = "".join(K.lobed_d(x, y, a, 5.2, lobes=5, spread=230) for x, y, a in specs[::2])
        out.fill(p.leaf, d)
    elif shape == "pinnate":
        for x, y, a in specs[::2]:
            K.frond(out, p.leaf_d, x, y, a, 9, w=0.9, pinnae=4, spread=0.5)
    else:
        prof = "lanceolate" if shape == "lanceolate" else "round" if shape == "round" else "ovate"
        w = 1.8 if shape == "lanceolate" else 3.2
        K.leaves(out, p.leaf, p.leaf_d, [(x, y, a, 6.4, w) for x, y, a in specs], prof)


def _young(f, p, out, rng):
    """Sapling on a nursery stake: a whip with a few true leaves."""
    stems = f.get("stems", 1)
    h = min(84, f["top"] + 6)
    _stake(out, CX + 8, SY - h * 0.6)
    tops = []
    lean = f.get("lean", 0) * 2 + {"oval": 0, "umbrella": 4, "clumps": -6}.get(f["form"], 0)
    for i in range(stems if stems > 1 else 1):
        a = (i - (stems - 1) / 2) * 7 if stems > 1 else lean
        top = (CX + a, SY - h * (0.86 if stems > 1 else 1))
        out.fill(WOOD, K.taper([(CX + a * 0.3, SY), (CX + a * 0.7, SY - h * 0.5), top], 2.8, 1.2))
        tops.append(top)
    out.line(WOOD_L, f"M{CX + 1} {SY - h * 0.3:.0f}h7", 1.1)
    if f["form"] == "vase":  # nursery-pruned: three short limbs open the vase
        x, y = tops[0]
        tops = [(x - 14, y - 4), (x + 14, y - 2), (x, y - 10)]
        out.fill(WOOD, "".join(K.taper([(x, y + 8), t], 1.6, 0.8) for t in tops))
    out.z = 1
    shape = f["leaf"]
    specs = []
    for x, y in tops:
        for j, side in enumerate((-1, 1, -1, 1, -1)):
            yy = y + 6 + j * 7
            specs.append((x, yy, side * (52 - j * 3), 12 - j * 0.6))
        specs.append((x, y, rng(-10, 10), 11))
    if shape == "lobed":
        out.fill(
            p.leaf,
            "".join(K.lobed_d(x, y, a, 5.4, lobes=5, spread=230) for x, y, a, _ in specs[::2]),
        )
        K.leaves(out, p.leaf_d, None, [(x, y, a, ln * 0.8, 2.4) for x, y, a, ln in specs[1::2]])
    elif shape == "pinnate":
        for x, y, a, ln in specs:
            K.frond(out, p.leaf, x, y, a, ln + 3, w=0.9, pinnae=4, spread=0.5)
    else:
        prof = "lanceolate" if shape == "lanceolate" else "round" if shape == "round" else "ovate"
        w = 3.8 if shape == "lanceolate" else 5
        K.leaves(out, p.leaf, p.leaf_d, [(x, y, a, ln, w) for x, y, a, ln in specs], prof)
    out.z = 0


def _tree(sp, p, stage, out, cls, rng):
    f = TREES[sp.key]
    if stage == "crecimiento":
        return _young(f, p, out, rng)
    cy = SY - f["top"]
    _trunks(f, p, out, cy, rng)
    out.z = 1
    lumps = _crown_lumps(f, cy, rng)
    _mass(out, p, lumps, rng)
    _rim_leaves(f, p, out, cy, rng, lumps)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        _bloom(f, p, heads, cy, rng)
    elif stage == "fruto":
        _fruit(f, p, heads, cy, rng)
    out.group(cls, heads, z=2)


# --- Potato, blueberry, grapevine -----------------------------------------------------


# the potato hill: overlapping lumps, and leaflets crowding its face
_PAPA_MOUND = ((-20, 8, 8), (-9, 13, 11), (6, 14, 11), (19, 8, 8))
# leaflets over the whole face of the mound, so it reads as foliage
_PAPA_FACE = (
    (-27, 8, -70),
    (-11, 9, -30),
    (-10, 20, -20),
    (0, 24, 5),
    (9, 19, 30),
    (20, 17, 50),
    (28, 10, 75),
)


def _papa(sp, p, stage, out, cls, rng):
    """Potato: a low, dense mound of compound leaves (a big end leaflet
    over pairs of smaller ones) on stems that arch out from the hill;
    clusters of white-lilac stars with a yellow cone on top while
    flowering; at harvest the haulm browns and slumps and the tubers sit
    at the soil line."""
    young = stage == "crecimiento"
    sc = 0.62 if young else 1.0
    ripe = stage == "fruto"
    leaf, dark = p.leaf, p.leaf_d
    # the hilled-up mound the plant grows out of
    K.blob(
        out,
        mix(dark, "#9A7E3A", 0.3) if ripe else shade(leaf, 0.24),
        [(CX + dx * sc, SY - dy * sc, r * sc) for dx, dy, r in _PAPA_MOUND],
    )
    stems, tips, specs = "", [], []
    for i in range(7):
        a = (i - 3) * 21 + rng(-5, 5)
        ln = (50 - abs(i - 3) * 4) * sc * (0.9 if ripe else 1)
        droop = (10 if ripe else 3) * (1 if a > 0 else -1)
        x, y = polar(CX, SY, a, ln)
        x += droop * 0.6
        y += abs(droop) * 0.8
        stems += f"M{CX} {SY}Q{K.P(CX + (x - CX) * 0.35, SY - ln * 0.75)} {K.P(x, y)}"
        tips.append((x, y, a))
        # one compound leaf per stem: terminal leaflet plus one pair
        specs.append((x, y, a, 11 * sc, 7.4 * sc))
        for t, ln_ in ((0.74, 8.6),):
            mx, my = CX + (x - CX) * t, SY + (y - SY) * t - 4 * sc * t
            specs += [(mx, my, a - 70, ln_ * sc, 5.2 * sc), (mx, my, a + 70, ln_ * sc, 5.2 * sc)]
    out.line(p.stem, stems, 1.5)
    # leaflets crowding the face of the mound
    specs += [(CX + dx * sc, SY - dy * sc, a, 8.4 * sc, 5.8 * sc) for dx, dy, a in _PAPA_FACE]
    out.z = 1
    K.leaves(out, leaf, dark, specs, "ovate")
    out.z = 0
    heads = Ink()
    if stage == "flor":
        for x, y, _a in tips[1:-1:2]:
            for dx, dy in ((-3, -6.4), (2.6, -9)):
                _star(heads, p.fl, p.fl_d, x + dx, y + dy, 3.1, ang=rng(0, 70), inner=0.5)
                heads.dots("#E8C43A", [(x + dx, y + dy)], 0.9)
    elif ripe:
        tubers = [(CX - 15, SY + 1), (CX - 3, SY + 2), (CX + 10, SY + 1), (CX + 20, SY + 2)]
        heads.line(p.fr_d, "".join(f"M{K.P(x - 2.4, y + 0.6)}h5.6" for x, y in tubers), 8.4)
        heads.line(p.fr, "".join(f"M{K.P(x - 2.4, y)}h4.8" for x, y in tubers), 7.4)
        heads.dots(
            p.fr_d, [(x + dx, y + dy) for x, y in tubers for dx, dy in ((-2, -1), (2, 1))], 0.5
        )
    out.group(cls, heads, z=2)


def _arandano(sp, p, stage, out, cls, rng):
    """Upright bush of many cane stems; small oval leaves; white bells at
    flor; clusters of dusty blue berries at harvest."""
    sc = 0.72 if stage == "crecimiento" else 1.0
    n = 6
    tips, canes = [], ""
    for i in range(n):
        a = (i - (n - 1) / 2) * 11 + rng(-3, 3)
        ln = (96 - abs(i - 2.5) * 9) * sc
        x, y = polar(CX, SY, a, ln)
        canes += f"M{CX + (i - 3) * 1.4:.1f} {SY}L{K.P(x, y)}"
        tips.append((x, y, a, ln))
    out.line(mix(WOOD, "#8A3A2A", 0.35), canes, 1.6)
    out.z = 1
    specs = []
    for _x, _y, a, ln in tips:
        for j, t in enumerate((0.5, 0.72, 0.94)):
            px, py = polar(CX, SY, a, ln * t)
            side = 1 if j % 2 else -1
            specs.append((px, py, a + side * 58, 7.6 * sc, 3.6 * sc))
    K.leaves(out, p.leaf, p.leaf_d, specs, "ovate")
    out.z = 0
    heads = Ink()
    if stage == "flor":
        for x, y, a, ln in tips:
            bells = [polar(CX, SY, a, ln * t) for t in (0.7, 0.88)]
            heads.line(p.fl_d, "".join(f"M{K.P(x + 2.4, y + 2.4)}v1.6" for x, y in bells), 3.6)
            heads.line(p.fl, "".join(f"M{K.P(x + 2, y + 2)}v1.6" for x, y in bells), 3)
    elif stage == "fruto":
        for x, y, a, ln in tips:
            bx, by = polar(CX, SY, a, ln * 0.8)
            berries = [(bx + dx, by + dy) for dx, dy in ((2, 3), (4.6, 4), (3, 6.4), (5.6, 7))]
            heads.dots(p.fr_d, [(x + 0.4, y + 0.5) for x, y in berries], 2)
            heads.dots(p.fr, berries, 1.7)
            heads.dots(p.fr_l, berries[::2], 0.5)
    out.group(cls, heads, z=2)


def _vid(sp, p, stage, out, cls, rng):
    """Grapevine trained on a post and wire (parral): twisted trunk, arms
    along the wire, palmate leaves, green flower clusters, then bunches."""
    young = stage == "crecimiento"
    post_h = 70 if young else 104
    out.fill(WOOD_L, f"M{CX + 36} {SY}V{SY - post_h - 2}h3V{SY}z")
    out.line(mix(WOOD_L, "#9A9A9A", 0.5), f"M6 {SY - post_h}H{CX + 40}", 0.7)
    tr = K.curve_pts((CX - 4, SY), (CX + 8, SY - 30), (CX - 10, SY - 60), (CX, SY - post_h), 7)
    out.fill(WOOD_D, K.taper(tr if not young else tr[:5], 7 if not young else 3.4, 3))
    y = SY - post_h
    if young:
        leaf_pts = [(CX - 2 + i * 6, SY - 40 - i * 6) for i in range(4)]
    else:
        out.fill(WOOD, K.taper([(CX, y), (CX - 26, y + 1), (CX - 52, y - 1)], 3.6, 1.6))
        out.fill(WOOD, K.taper([(CX, y), (CX + 20, y - 1), (CX + 38, y + 1)], 3.6, 1.6))
        leaf_pts = [(x, y + rng(-6, 2)) for x in range(int(CX - 50), int(CX + 40), 13)]
        leaf_pts += [(x + 4, y - 10 + rng(-3, 3)) for x in range(int(CX - 40), int(CX + 34), 19)]
    out.z = 1
    out.fill(
        p.leaf_d,
        "".join(K.lobed_d(x + 0.8, y + 1, 180, 7.2, lobes=5, spread=260) for x, y in leaf_pts[::2]),
    )
    out.fill(p.leaf, "".join(K.lobed_d(x, y, 180, 6.4, lobes=5, spread=260) for x, y in leaf_pts))
    out.line(p.leaf_d, "".join(f"M{K.P(x, y)}l0-5" for x, y in leaf_pts[::3]), 0.6)
    out.z = 0
    heads = Ink()
    hang = [(CX - 36, y + 8), (CX - 12, y + 9), (CX + 14, y + 8)]
    if stage == "flor":
        for x, yy in hang:
            heads.dots(
                p.fl, [(x + dx, yy + dy) for dx, dy in ((0, 0), (2, 2), (-2, 2), (0, 4))], 1.3
            )
    elif stage == "fruto":
        for x, yy in hang:
            rows = ((-1, 0, 1), (-1, 0, 1), (-0.5, 0.5), (0,))  # a tapering bunch
            berries = [(x + dx * 3, yy + r * 3) for r, dxs in enumerate(rows) for dx in dxs]
            heads.dots(p.fr_d, [(bx + 0.4, by + 0.5) for bx, by in berries], 1.6)
            heads.dots(p.fr, berries, 1.35)
    out.group(cls, heads, z=2)


# --- demo-v4 S5: own drawings for the crops that borrowed one --------------------
#
# Spinach, rocket, radish, beet, pea and cucumber used to wear lettuce,
# carrot, bean and squash bodies in their own colors. Each now has the
# silhouette a beginner knows from the market and the garden center.


def _spoon_rosette(out, p, n, spread, ln, w, rng, color=None, dark=None, stalk=0.34):
    """Leaves on visible stalks fanned from the crown: the stalk is a
    stroke, the blade a leaf from where the stalk ends."""
    stalks = ""
    specs = []
    for i in range(n):
        a = -spread + 2 * spread * i / (n - 1) + rng(-5, 5)
        sx, sy = polar(CX, SY - 1, a, ln * stalk)
        stalks += f"M{CX} {SY - 1}L{K.P(sx, sy)}"
        specs.append((sx, sy, a * 1.08, ln * (1 - stalk), w))
    return stalks, specs


def _espinaca(sp, p, stage, out, cls, rng):
    """Spinach: an open rosette of dark, glossy spoon leaves held up on
    short stalks, a pale midrib on each; it bolts into a stalk of small
    green-yellow tassels."""
    sc = {"crecimiento": 0.7, "flor": 0.9, "fruto": 1.1}[stage]
    stalks, specs = _spoon_rosette(out, p, 7, 62, 40 * sc, 15 * sc, rng)
    out.line(p.stem, stalks, 1.6)
    out.z = 1
    back = [s for i, s in enumerate(specs) if i % 2]
    front = [s for i, s in enumerate(specs) if not i % 2]
    K.leaves(out, p.leaf_b, None, back, "round")
    K.leaves(out, p.leaf, p.leaf_d, front, "round")
    out.line(tint(p.leaf, 0.35), "".join(
        f"M{K.P(x, y)}L{K.P(*polar(x, y, a, ln * 0.7))}" for x, y, a, ln, _w in front
    ), 0.8)  # fmt: skip
    out.z = 0
    if stage == "flor":
        top = SY - 92
        _cubic_line(out, p.stem, (CX, SY - 10), (CX + 2, SY - 50), (CX - 2, top), 2)
        heads = Ink()
        tufts = [(CX + (3 if i % 2 else -3), SY - 30 - i * 11) for i in range(6)]
        heads.dots(shade(p.fl, 0.25), [(x + 0.6, y + 0.6) for x, y in tufts], 2.6)
        heads.dots(p.fl, tufts, 2.2)
        out.group(cls, heads, z=2)


def _rucula(sp, p, stage, out, cls, rng):
    """Rocket: a loose fountain of long, deeply cut leaves (lobes like the
    rungs of a ladder); it bolts into a branched stalk of cream four-petal
    flowers veined in violet."""
    sc = {"crecimiento": 0.72, "flor": 0.9, "fruto": 1.08}[stage]
    out.z = 1
    for i in range(7):
        a = -60 + i * 20 + rng(-6, 6)
        ln = (46 - abs(i - 3.5) * 4) * sc
        color = p.leaf if i % 2 else p.leaf_b
        mid = ""
        lobes = []
        for t in (0.34, 0.56, 0.76):
            bx, by = polar(CX, SY - 1, a, ln * t)
            for side in (-1, 1):
                lobes.append((bx, by, a + side * 62, 7 * sc * (1.1 - t * 0.5), 3.6 * sc))
        tx, ty = polar(CX, SY - 1, a, ln * 0.78)
        lobes.append((tx, ty, a, ln * 0.24, 5 * sc))
        mid += f"M{CX} {SY - 1}L{K.P(tx, ty)}"
        K.leaves(out, color, None, lobes, "ovate")
        out.line(color, mid, 1.8 * sc)
    out.z = 0
    if stage == "flor":
        top = SY - 96
        _cubic_line(out, p.stem, (CX, SY - 12), (CX - 2, SY - 54), (CX + 1, top), 1.8)
        heads = Ink()
        spots = [(CX - 12, top + 14), (CX + 11, top + 20), (CX - 1, top + 2), (CX + 4, top + 34)]
        branches = "".join(f"M{CX} {K.num(y + 10)}L{K.P(x, y)}" for x, y in spots)
        heads.line(p.stem, branches, 1)
        for x, y in spots:
            _star(heads, p.fl, None, x, y, 4.6, ang=45, inner=0.22, n=4)
            heads.line("#8A6AA0", f"M{K.P(x - 2, y - 2)}l4 4M{K.P(x + 2, y - 2)}l-4 4", 0.5)
        out.group(cls, heads, z=2)


def _rabanito(sp, p, stage, out, cls, rng):
    """Radish: a small upright tuft of rough leaves over a round magenta
    root that sits half out of the soil at harvest; it bolts into a branched
    stalk of pale pink four-petal flowers."""
    sc = {"crecimiento": 0.7, "flor": 0.85, "fruto": 1.0}[stage]
    out.z = 1
    specs = []
    for i in range(6):
        off = i - 2.5
        specs.append(
            (CX + off * 1.6, SY - 6, off * 22 + rng(-5, 5), (34 - abs(off) * 3) * sc, 9 * sc)
        )
    K.leaves(out, p.leaf_b, None, specs[::2], "ovate", serrate=4)
    K.leaves(out, p.leaf, p.leaf_d, specs[1::2], "ovate", serrate=4)
    out.line(p.stem, "".join(f"M{K.P(x, SY - 2)}L{K.P(x, y)}" for x, y, *_ in specs), 1.2)
    out.z = 0
    heads = Ink()
    if stage == "fruto":
        r = 9
        _ball(heads, p.fr, p.fr_d, p.fr_l, CX, SY - r * 0.55, r)
        heads.line(tint(p.fr, 0.6), f"M{CX} {K.num(SY + r * 0.4)}v6", 0.8)
    elif stage == "crecimiento":
        heads.dots(p.fr_l, [(CX, SY - 1.5)], 2.6)  # a pale shoulder, not the ripe root yet
    elif stage == "flor":
        top = SY - 88
        _cubic_line(out, p.stem, (CX, SY - 10), (CX + 3, SY - 50), (CX, top), 1.8)
        spots = [
            (CX - 10, top + 12),
            (CX + 9, top + 18),
            (CX, top),
            (CX - 6, top + 28),
            (CX + 7, top + 36),
        ]
        heads.line(p.stem, "".join(f"M{CX} {K.num(y + 8)}L{K.P(x, y)}" for x, y in spots), 0.9)
        for x, y in spots:
            _star(heads, p.fl, None, x, y, 4.2, ang=45, inner=0.24, n=4)
        heads.dots("#C06A9A", spots, 0.9)
    out.group(cls, heads, z=2)


def _remolacha(sp, p, stage, out, cls, rng):
    """Beet: broad glossy leaves on crimson stalks, crimson veins on the
    blades, and the dark red root shouldering out of the soil at harvest;
    it bolts into a tall spike of small green clusters."""
    sc = {"crecimiento": 0.72, "flor": 0.88, "fruto": 1.0}[stage]
    stalks, specs = _spoon_rosette(out, p, 6, 54, 50 * sc, 18 * sc, rng, stalk=0.42)
    rib = mix(p.fr, "#E0506A", 0.3)  # the crimson of the stalks, brighter than the root
    out.line(rib, stalks, 2)
    out.z = 1
    K.leaves(out, p.leaf_b, None, specs[::2], "ovate")
    K.leaves(out, p.leaf, p.leaf_d, specs[1::2], "ovate")
    out.line(rib, "".join(
        f"M{K.P(x, y)}L{K.P(*polar(x, y, a, ln * 0.75))}" for x, y, a, ln, _w in specs
    ), 1)  # fmt: skip
    out.z = 0
    heads = Ink()
    if stage == "fruto":
        r = 11
        _ball(heads, p.fr, p.fr_d, mix(p.fr, "#FFFFFF", 0.35), CX, SY - r * 0.45, r)
        heads.line(p.fr_d, f"M{CX} {K.num(SY + r * 0.5)}v8", 1)
    elif stage == "flor":
        top = SY - 98
        _cubic_line(out, p.stem, (CX, SY - 12), (CX - 2, SY - 56), (CX + 1, top), 2.2)
        knots = [(CX + (2.4 if i % 2 else -2.4), top + 6 + i * 7) for i in range(8)]
        heads.dots(shade(p.fl, 0.25), [(x + 0.5, y + 0.5) for x, y in knots], 2.2)
        heads.dots(p.fl, knots, 1.8)
    out.group(cls, heads, z=2)


def _arveja(sp, p, stage, out, cls, rng):
    """Pea: a pale vine climbing a net strung between two stakes — paired
    round leaflets, big leafy stipules and curly tendrils gripping the
    strings; white winged flowers; fat pods hanging with the peas showing."""
    young = stage == "crecimiento"
    top = SY - (66 if young else 108)
    xl, xr = CX - 22, CX + 22
    out.line(WOOD_L, f"M{xl} {SY}V{top}M{xr} {SY}V{top}", 1.8)
    net = "".join(f"M{xl} {K.num(y)}H{xr}" for y in range(SY - 14, top, -14))
    net += "".join(f"M{x} {SY}V{top}" for x in range(xl + 11, xr, 11))
    out.line(mix(WOOD_L, "#C9C2B0", 0.6), net, 0.5)
    h = SY - top - 6
    d, nodes = f"M{CX - 3} {SY}", []
    for i in range(6 if young else 9):
        y = SY - h * (i + 1) / (6 if young else 9)
        x = CX - 3 + (5 if i % 2 else -5)
        d += f"L{K.P(x, y)}"
        nodes.append((x, y, 1 if i % 2 else -1))
    out.line(p.stem, d, 1.4)
    out.z = 1
    specs, stipules, curls = [], [], ""
    for x, y, side in nodes:
        specs += [(x, y, side * 70 + a, 7.5, 4.6) for a in (-20, 20)]
        stipules.append((x, y + 1.5, side * 120, 6, 5))  # the leafy stipule
        ex, ey = polar(x, y, side * 35, 12)
        curls += f"M{K.P(x, y)}L{K.P(ex, ey)}q{K.nums(side * 3, -1, side * 2, 2)}"
    K.leaves(out, p.leaf_l, None, stipules, "round")
    K.leaves(out, p.leaf, p.leaf_d, specs, "round")
    out.line(p.stem, curls, 0.7)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        for x, y, side in nodes[1::2]:
            fx = x + side * 9
            heads.fill(p.fl, K.ellipse_d(fx, y - 2, 3.8, 3.2))
            heads.fill(mix(p.fl, "#D8DCE8", 0.6), K.ellipse_d(fx + side * 2, y + 0.5, 2.2, 2))
    elif stage == "fruto":
        for x, y, side in nodes[1:-1:2]:
            px_ = x + side * 7
            heads.fill(p.fr_d, K.ellipse_d(px_ + 0.6, y + 9.6, 3.4, 10))
            heads.fill(p.fr, K.ellipse_d(px_, y + 9, 3, 9.4))
            heads.dots(p.fr_l, [(px_, y + 4 + k * 4.4) for k in range(3)], 1.1)
    out.group(cls, heads, z=2)


def _pepino(sp, p, stage, out, cls, rng):
    """Cucumber: a vine climbing an A-frame of canes, pointed heart leaves
    with three lobes, small yellow flowers and long dark cucumbers hanging
    straight down, warty and striped (the squash sprawls on the ground)."""
    young = stage == "crecimiento"
    top = SY - (70 if young else 110)
    out.line(WOOD_L, f"M{CX - 26} {SY}L{CX - 3} {top}M{CX + 26} {SY}L{CX + 3} {top}", 2)
    out.line(mix(WOOD_L, "#C9C2B0", 0.6), "".join(
        f"M{K.num(CX - 26 + 23 * t)} {K.num(SY - (SY - top) * t)}H{K.num(CX + 26 - 23 * t)}"
        for t in (0.25, 0.5, 0.75)
    ), 0.6)  # fmt: skip
    h = SY - top - 4
    pts = []
    d = f"M{CX} {SY}"
    for i in range(5 if young else 8):
        t = (i + 1) / (5 if young else 8)
        y = SY - h * t
        half = 26 - 23 * t
        x = CX + (half - 3) * (1 if i % 2 else -1)
        d += f"Q{K.P(CX, y + h / 16)} {K.P(x, y)}"
        pts.append((x, y, 1 if i % 2 else -1))
    out.line(p.stem, d, 1.5)
    out.z = 1
    leaves = ""
    shades = ""
    for x, y, side in pts:
        # a leaf on each side of every node: outward big, inward smaller
        for k, (dx, ang, r) in enumerate(((side * 5, side * 50, 12.5), (-side * 6, -side * 40, 9))):
            lx, ly = x + dx, y - 3 - k * 2
            leaves += K.lobed_d(lx, ly, ang, r, lobes=3, depth=0.6, spread=150)
            shades += K.lobed_d(lx, ly, ang, r, lobes=3, depth=0.6, spread=150, half=True)
    out.fill(p.leaf, leaves)
    out.fill(p.leaf_d, shades)
    out.z = 0
    heads = Ink()
    if stage == "flor":
        for x, y, side in pts[1::2]:
            _star(heads, p.fl, p.fl_d, x - side * 6, y + 4, 4.2, ang=10, inner=0.55)
    elif stage == "fruto":
        for x, y, side in pts[1:-1:2]:
            cx_, cy_ = x - side * 7, y + 12
            heads.fill(p.fr_d, K.ellipse_d(cx_ + 0.6, cy_ + 0.6, 3.6, 12))
            heads.fill(p.fr, K.ellipse_d(cx_, cy_, 3.2, 11.6))
            heads.line(tint(p.fr, 0.35), f"M{K.P(cx_ - 1, cy_ - 9)}v17", 0.8)
            heads.dots(shade(p.fr, 0.45), [(cx_ + 1.2, cy_ - 6 + k * 4) for k in range(4)], 0.5)
    out.group(cls, heads, z=2)


# maize silk: the rusty tuft at the tip of every ear
MAIZE_SILK = "#A8643A"
_HUSK = "#9DBE6A"


def _maiz(sp, p, stage, out, cls, rng):
    """Corn: a stout jointed stalk on brace roots, long ribbon blades that
    climb out from the stalk and arch over until their tips hang, a
    branched straw tassel on top and husked ears in the leaf axils with a
    rusty tuft of silk."""
    young = stage == "crecimiento"
    h = 70 if young else 118
    top = SY - h
    lean = 1.5
    # brace roots at the foot
    if not young:
        out.line(
            shade(p.stem, 0.15),
            "".join(f"M{K.P(CX + dx * 0.25, SY - 7)}L{K.P(CX + dx, SY)}" for dx in (-6, -3, 3, 6)),
            1.3,
        )
    out.fill(p.stem, K.taper([(CX, SY), (CX + lean, SY - h * 0.5), (CX, top)], 5.6, 2.6))
    nodes = (0.14, 0.27, 0.4, 0.52, 0.63, 0.74, 0.84) if not young else (0.2, 0.42, 0.62, 0.8)
    out.line(
        shade(p.stem, 0.2),
        "".join(f"M{K.num(CX - 2.6)} {K.num(SY - h * t)}h5" for t in nodes),
        0.9,
    )
    blades, backs, ribs = "", "", ""
    for i, t in enumerate(nodes):
        side = 1 if i % 2 else -1
        y0 = SY - h * t
        reach = (52 if not young else 34) * (1.08 - t * 0.5) + rng() * 4
        rise = reach * (0.55 - t * 0.2)
        droop = reach * (0.5 + (1 - t) * 0.35)
        p0 = (CX, y0)
        p1 = (CX + side * 3, y0 - rise * 0.9)  # the sheath hugs the stalk
        p2 = (CX + side * reach * 0.62, y0 - rise * 1.05)
        p3 = (CX + side * reach, y0 - rise + droop)
        d, pts = K.blade(p0, p1, p2, p3, (6.4 if not young else 4.6) * (1.05 - t * 0.3))
        if i in (1, 4):  # two blades turn away and sit behind, in shade
            backs += d
        else:
            blades += d
            ribs += "M" + "L".join(K.P(x, y) for x, y in pts[2:-2])
    out.fill(p.leaf_d, backs, z=0)
    out.fill(p.leaf, blades, z=1)
    out.line(p.leaf_l, ribs, 0.6, z=1)
    heads = Ink()
    if stage in ("flor", "fruto"):
        straw = p.fl if stage == "flor" else mix(p.fl, "#A88A52", 0.45)
        tip_y = top - 15
        d = f"M{CX} {K.num(top + 2)}V{K.num(tip_y)}"
        for j, (side, ln) in enumerate(((-1, 15), (1, 16), (-1, 12), (1, 12), (-1, 9), (1, 9))):
            by = top - 2 - j // 2 * 3.4
            ex = CX + side * ln
            d += f"M{CX} {K.num(by)}Q{K.P(CX + side * ln * 0.55, by - 7)} {K.P(ex, by + 3)}"
        heads.line(straw, d, 1.3)
        if stage == "flor":  # anthers dangling from the branches
            heads.dots(
                shade(p.fl, 0.25),
                [(CX + s_ * k, top - 4 - k * 0.2) for s_ in (-1, 1) for k in (4, 8, 12)]
                + [(CX, tip_y + k * 3) for k in range(3)],
                0.8,
            )
    ears = ((0.46, 1),) if stage == "flor" else ((0.46, 1), (0.33, -1)) if stage == "fruto" else ()
    for t, side in ears:
        bx, by = CX + side * 2.5, SY - h * t
        ang = side * 26
        big = stage == "fruto"
        ln, wd = (24, 8) if big else (15, 5)
        # husk: the ear body wrapped in pale leaves
        K.leaf(heads, _HUSK, shade(_HUSK, 0.3), bx, by, ang, ln, wd, "lanceolate")
        if big:
            # the husk parts along the ear: a strip of golden kernels
            a0, a1 = polar(bx, by, ang, ln * 0.22), polar(bx, by, ang, ln * 0.7)
            heads.line(p.fr, f"M{K.P(*a0)}L{K.P(*a1)}", 3)
            heads.dots(
                shade(p.fr, 0.25),
                [polar(bx, by, ang, ln * f) for f in (0.3, 0.42, 0.54, 0.66)],
                0.5,
            )
            # a loose husk leaf flaring off the ear
            K.leaf(heads, p.leaf_l, None, bx, by, ang + side * 16, ln * 0.95, 3.6, "lanceolate")
        sx, sy = polar(bx, by, ang, ln)
        silk = "".join(
            f"M{K.P(sx, sy)}q{K.nums(side * k * 1.2, -3.4, side * (k * 2.4 + 1.6), -0.6 + k * 0.9)}"
            for k in (-1, 0, 1, 2)
        )
        heads.line(MAIZE_SILK, silk, 0.7)
    out.group(cls, heads, z=2)


def _cubic_line(out, color, p0, p1, p3, w):
    """A gently bent stalk from p0 to p3 (one quadratic through p1)."""
    out.line(color, f"M{K.P(*p0)}Q{K.P(*p1)} {K.P(*p3)}", w)


DRAW_KEY_V4 = dict.fromkeys(TREES, _tree)
DRAW_KEY_V4.update(
    {
        "solanum-tuberosum": _papa,
        "vaccinium-corymbosum": _arandano,
        "vitis-vinifera": _vid,
        "spinacia-oleracea": _espinaca,
        "eruca-vesicaria": _rucula,
        "raphanus-sativus": _rabanito,
        "beta-vulgaris": _remolacha,
        "pisum-sativum": _arveja,
        "cucumis-sativus": _pepino,
        "zea-mays": _maiz,
    }
)
