"""Drawing toolkit for the v2 plant art (see docs/plant-art.md).

Everything here works in absolute viewBox units: shapes are generated in
a local frame (base at the origin, growing toward the tip) and projected
in Python, so the emitted SVG needs no per-leaf transforms and every run
of same-colored shapes collapses into ONE ``<path>``. That is what keeps a
rich, two-tone plant under the per-SVG byte budget.

Conventions:
- angles are degrees clockwise from straight up (0 = up, 90 = right),
  the same convention the older ``parts.leaf`` transforms use;
- light comes from the upper left: of each leaf's two halves the one
  farther from the light is painted in the shade tone;
- no outlines: form comes from flat fills, a shade tone and a few tint
  highlights. Stems are round-capped strokes, trunks tapered fills.
"""

import math
import re

# --- Color ---------------------------------------------------------------


def _rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _hex(r: float, g: float, b: float) -> str:
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(v))) for v in (r, g, b)))


def mix(a: str, b: str, t: float) -> str:
    """Linear blend from color ``a`` (t=0) to ``b`` (t=1)."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(*(x + (y - x) * t for x, y in zip(ra, rb, strict=True)))


# Shade toward a cool deep green-blue, light toward a warm cream: the
# two-tone reads as sunlight, not as "the same color but grey".
SHADOW = "#13261E"
SUN = "#FFF6DC"


def shade(c: str, t: float = 0.3) -> str:
    return mix(c, SHADOW, t)


def tint(c: str, t: float = 0.3) -> str:
    return mix(c, SUN, t)


WOOD = "#8A5B3B"
WOOD_D = "#6A4129"
WOOD_L = "#A8774F"


# --- Geometry --------------------------------------------------------------


def direction(ang: float) -> tuple[float, float]:
    a = math.radians(ang)
    return math.sin(a), -math.cos(a)


def polar(x: float, y: float, ang: float, r: float) -> tuple[float, float]:
    dx, dy = direction(ang)
    return x + dx * r, y + dy * r


def bez(p0, p1, p2, p3, t: float) -> tuple[float, float]:
    mt = 1 - t
    return (
        mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
        mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1],
    )


def bez_tangent(p0, p1, p2, p3, t: float) -> float:
    """Heading (deg, our convention) of a cubic at ``t``."""
    mt = 1 - t
    dx = 3 * mt * mt * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0])
    dy = 3 * mt * mt * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1])
    return math.degrees(math.atan2(dx, -dy))


def P(x: float, y: float) -> str:
    return nums(x, y)


# --- Ink buffer --------------------------------------------------------------


def num(v: float) -> str:
    """Compact number: one decimal, no trailing zeros, no leading zero."""
    t = f"{v:.1f}".rstrip("0").rstrip(".")
    if t.startswith("0."):
        t = t[1:]
    elif t.startswith("-0."):
        t = "-" + t[2:]
    return "0" if t in ("", "-0", "-") else t


def nums(*vs: float) -> str:
    """Join numbers with the fewest separators SVG path grammar allows."""
    out, prev = "", ""
    for v in vs:
        t = num(v)
        if out and not (t[0] == "-" or (t[0] == "." and "." in prev)):
            out += " "
        out += t
        prev = t
    return out


class Ink:
    """Paint buffer with merged paths.

    Shapes are bucketed by depth ``z`` (lower paints first); inside one
    depth every shape of the same paint joins ONE path, placed where that
    paint first appeared. So callers paint bases before shades and use
    ``z`` only where order across paints matters (trunk < leaves).
    """

    def __init__(self):
        self.items: list = []  # [z, key, d-list] | [z, ("raw", i), svg]
        self.z = 0
        self._index: dict = {}

    def _add(self, key, d: str, z=None) -> None:
        z = self.z if z is None else z
        k = (z, key)
        if k in self._index:
            self._index[k][2].append(d)
        else:
            item = [z, key, [d]]
            self._index[k] = item
            self.items.append(item)

    def fill(self, color: str, d: str, z=None) -> "Ink":
        self._add(("f", color, 0), d, z)
        return self

    def line(self, color: str, d: str, w: float, z=None) -> "Ink":
        self._add(("s", color, round(w, 1)), d, z)
        return self

    def dots(self, color: str, pts, r: float, z=None) -> "Ink":
        """Round dots as zero-length round-capped strokes (tiny markup)."""
        if pts:
            self.line(color, "".join(f"M{nums(x, y)}h0" for x, y in pts), 2 * r, z)
        return self

    def raw(self, svg: str, z=None, native: bool = False) -> "Ink":
        """Pre-built markup. ``native`` marks markup in plain viewBox units
        (the transform primitives in ``parts``); it is scaled back up so it
        sits right inside the half-unit output grid."""
        if svg:
            z = self.z if z is None else z
            self.items.append([z, ("raw", len(self.items)), [svg]])
        return self

    def group(self, cls: str, sub: "Ink", z=None) -> "Ink":
        body = sub.svg()
        if body:
            self.raw(f'<g class="{cls}">{body}</g>' if cls else body, z)
        return self

    def svg(self) -> str:
        """Fills go on the integer half-unit grid inside ``scale(.5)``
        groups; strokes stay in viewBox units (rasterizers that ignore the
        scale on stroke widths then still agree with the browser)."""
        runs: list = []  # [scaled?, markup]

        def put(scaled, markup):
            if runs and runs[-1][0] == scaled and scaled:
                runs[-1][1] += markup
            else:
                runs.append([scaled, markup])

        for _z, key, ds in sorted(self.items, key=lambda it: it[0]):
            if key == "native" or key[0] == "raw":
                put(False, "".join(ds))
            elif key[0] == "f":
                put(True, f'<path d="{compact("".join(ds))}" fill="{key[1]}"/>')
            else:
                put(
                    False,
                    f'<path d="{compact("".join(ds), False)}" stroke="{key[1]}" '
                    f'stroke-width="{num(key[2])}" fill="none" stroke-linecap="round"/>',
                )
        return "".join(f'<g transform="scale({1 / GRID:g})">{m}</g>' if sc else m for sc, m in runs)


# --- Shapes ------------------------------------------------------------------


def _rel(cmd: str, pts, origin) -> str:
    """Relative command: every point as a delta from ``origin``."""
    ox, oy = origin
    vals = []
    for x, y in pts:
        vals += [x - ox, y - oy]
    return cmd + nums(*vals)


def circle_d(x: float, y: float, r: float) -> str:
    return (
        f"M{nums(x - r, y)}a{nums(r, r)} 0 1 0 {nums(2 * r)} 0a{nums(r, r)} 0 1 0 {nums(-2 * r)} 0"
    )


def ellipse_d(x: float, y: float, rx: float, ry: float) -> str:
    arc = f"a{nums(rx, ry)} 0 1 0"
    return f"M{nums(x - rx, y)}{arc} {nums(2 * rx)} 0{arc} {nums(-2 * rx)} 0"


def poly_d(pts) -> str:
    """Closed polygon with relative segments (rounded deltas so error
    never accumulates: each delta is taken from the rounded previous point)."""
    x0, y0 = round(pts[0][0], 1), round(pts[0][1], 1)
    out = f"M{nums(x0, y0)}l"
    vals = []
    px, py = x0, y0
    for x, y in pts[1:]:
        x, y = round(x, 1), round(y, 1)
        vals += [x - px, y - py]
        px, py = x, y
    return out + nums(*vals) + "z"


def taper(pts, w0: float, w1: float) -> str:
    """Filled stroke of a polyline tapering from width w0 to w1 (trunks)."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = math.hypot(dx, dy) or 1
        nx, ny = -dy / ll, dx / ll
        w = (w0 + (w1 - w0) * i / max(1, n - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return poly_d(left + right[::-1])


def curve_pts(p0, p1, p2, p3, n: int = 8):
    return [bez(p0, p1, p2, p3, i / n) for i in range(n + 1)]


def blade(p0, p1, p2, p3, w: float, n: int = 12):
    """A grass blade along one cubic (corn, grasses): a narrow sheath at
    the base, widest near a third of its length, tapering to a fine tip.
    Returns the outline ``d`` and the centerline points (for a midrib)."""
    pts = curve_pts(p0, p1, p2, p3, n)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = math.hypot(dx, dy) or 1
        t = i / n
        half = w / 2 * min(1, 0.55 + t * 1.6) * (1 - t**1.7)
        left.append((x - dy / ll * half, y + dx / ll * half))
        right.append((x + dy / ll * half, y - dx / ll * half))
    return poly_d(left + right[-2::-1]), pts  # the tip is shared


# Leaf half-outlines as one cubic from base (0,0) to tip (1,0) in a frame
# of (along, across); ``across`` is scaled by the leaf width.
PROFILES = {
    "ovate": ((0.08, 0.95), (0.62, 1.05)),
    "round": ((-0.12, 1.0), (0.82, 1.2)),
    "lanceolate": ((0.22, 0.7), (0.62, 0.55)),
    "needle": ((0.15, 0.5), (0.7, 0.35)),
    "strap": ((0.3, 0.6), (0.85, 0.5)),
    "heart": ((-0.3, 1.25), (0.62, 1.05)),
    "petal": ((0.05, 1.1), (0.9, 1.3)),
    "spike": ((0.1, 0.9), (0.75, 0.75)),
}


class Leaf:
    """Projected leaf geometry: ``full`` and ``half`` (shade side) path data."""

    def __init__(self, x, y, ang, length, width, profile="ovate", bend=0.0, serrate=0):
        x, y = round(x, 1), round(y, 1)
        dx, dy = direction(ang)
        nx, ny = -dy, dx  # unit normal pointing to the leaf's right

        def w(s, p):
            p = p * width + bend * length * s * s  # bend curls the leaf sideways
            return round(x + dx * s * length + nx * p, 1), round(y + dy * s * length + ny * p, 1)

        c1, c2 = PROFILES[profile]
        tip = w(1, 0)
        o = (x, y)
        if serrate:
            right = [w(s, p) for s, p in self._serrated(c1, c2, serrate, 1)] + [tip]
            left = [w(s, p) for s, p in self._serrated(c1, c2, serrate, -1)] + [tip]
            self.full = poly_d([o] + right + left[-2::-1])
            halves = (poly_d([o] + right), poly_d([o] + left))
        else:
            r1, r2 = w(*c1), w(*c2)
            l1, l2 = w(c1[0], -c1[1]), w(c2[0], -c2[1])
            m = f"M{nums(x, y)}"
            right = _rel("c", (r1, r2, tip), o)
            back = _rel("c", (l2, l1, o), tip)
            self.full = m + right + back + "z"
            halves = (m + right + "z", m + _rel("c", (l1, l2, tip), o) + "z")
        # The half whose side faces away from the upper-left light is shaded.
        right_away = (nx + ny) > 0
        self.half = halves[0] if right_away else halves[1]
        self.tip = tip

    @staticmethod
    def _serrated(c1, c2, teeth, sign):
        pts = []
        n = teeth * 2
        for i in range(1, n):
            t = i / n
            s, p = bez((0, 0), c1, c2, (1, 0), t)
            k = 1.12 if i % 2 else 0.86
            pts.append((s, sign * p * k))
        return pts


def leaf(ink: Ink, color: str, dark: str, x, y, ang, length, width, profile="ovate", **kw):
    """Paint one two-tone leaf into ``ink``; returns its tip point."""
    lf = Leaf(x, y, ang, length, width, profile, **kw)
    ink.fill(color, lf.full)
    if dark:
        ink.fill(dark, lf.half)
    return lf.tip


def leaves(ink: Ink, color: str, dark: str, specs, profile="ovate", **kw):
    """Many leaves; ``specs`` = [(x, y, ang, length, width), ...]."""
    geo = [Leaf(*s, profile=profile, **kw) for s in specs]
    for g in geo:
        ink.fill(color, g.full)
        if dark:
            ink.fill(dark, g.half)
    return geo


def needles(ink: Ink, color: str, specs, w: float) -> None:
    """Needle leaves as single short round-capped strokes (romero, lavanda)."""
    d = ""
    for x, y, ang, ln in specs:
        ex, ey = polar(x, y, ang, ln)
        d += f"M{nums(x, y)}l{nums(ex - x, ey - y)}"
    ink.line(color, d, w)


def lobed_d(x, y, ang, r, lobes=5, depth=0.45, spread=300.0, half=False):
    """Palmate leaf (squash, passionflower): rounded lobes fanned over
    ``spread`` degrees around the stalk direction. ``half`` returns only
    the lobes right of the midline plus the center (the shade side)."""
    out = ""
    step = spread / (lobes - 1)
    a0 = ang - spread / 2
    cur = None
    for i in range(lobes):
        a = a0 + i * step
        lobe_r = r * (1 - 0.25 * abs(i - (lobes - 1) / 2) / ((lobes - 1) / 2))
        if half and a < ang - 1:
            continue
        v1 = polar(x, y, a - step / 2, r * depth)
        if cur is None:
            out = f"M{nums(x, y)}L{nums(*v1)}" if half else f"M{nums(*v1)}"
            cur = v1
        t1 = polar(x, y, a - step * 0.28, lobe_r * 0.9)
        tp = polar(x, y, a, lobe_r)
        t2 = polar(x, y, a + step * 0.28, lobe_r * 0.9)
        v2 = polar(x, y, a + step / 2, r * depth)
        out += _rel("q", (t1, tp), cur) + _rel("q", (t2, v2), tp)
        cur = v2
    return out + "z"


def blob(ink: Ink, color: str, circles, z=None) -> None:
    """Union of disks (crowns, mounds) as round-capped dots, one path per
    radius bucket."""
    buckets: dict = {}
    for x, y, r in circles:
        buckets.setdefault(round(r * 2) / 2, []).append((x, y))
    for r in sorted(buckets, reverse=True):
        ink.dots(color, buckets[r], r, z)


def frond(ink: Ink, color: str, x, y, ang, length, w=0.9, pinnae=5, spread=0.42) -> None:
    """Feathery frond (fennel, carrot) as strokes: a rachis plus forked
    pinnae, all in one merged path."""
    d = ""
    tx, ty = polar(x, y, ang, length)
    d += f"M{nums(x, y)}l{nums(tx - x, ty - y)}"
    for i in range(pinnae):
        t = 0.3 + 0.7 * i / pinnae
        bx, by = polar(x, y, ang, length * t)
        ln = length * spread * (1.1 - t * 0.6)
        for side in (-1, 1):
            ex, ey = polar(bx, by, ang + side * 50, ln)
            d += f"M{nums(bx, by)}l{nums(ex - bx, ey - by)}"
    ink.line(color, d, w)


# --- Output grid ----------------------------------------------------------------
#
# Paths are authored in viewBox units with decimals, then re-emitted on a
# half-unit grid as integers (x2) inside one ``scale(.5)`` group. Integers
# with relative commands are ~35% smaller than one-decimal absolute
# coordinates, and the snapping is done on absolute positions so long
# relative chains never drift.

GRID = 2
_TOK = re.compile(r"[AaCcHhLlMmQqVvZz]|-?\d*\.?\d+(?:[eE][+-]?\d+)?")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "A": 7, "Z": 0}


def _g(v: float) -> int:
    return math.floor(v * GRID + 0.5)


def _ints(vals) -> str:
    out = ""
    for v in vals:
        t = str(v)
        if out and t[0] != "-":
            out += " "
        out += t
    return out


def compact(d: str, grid_units: bool = True) -> str:
    """Re-emit path data snapped to the half-unit grid, relative commands
    after each moveto, snapping absolute positions (no accumulated drift).

    ``grid_units`` prints grid integers (for paths inside the scale(.5)
    group); otherwise values are printed back in viewBox units (x.5)."""
    fmt = _ints if grid_units else (lambda vals: nums(*(v / GRID for v in vals)))
    toks = _TOK.findall(d)
    i, cmd = 0, ""
    cx = cy = sx = sy = 0.0  # exact current / subpath start
    gx = gy = gsx = gsy = 0  # snapped current / subpath start
    out = []
    last = ""

    def emit(c, vals):
        nonlocal last
        s = fmt(vals)
        if c == last and c not in "Mm":
            out.append((" " if s[0] != "-" else "") + s)
        else:
            out.append(c + s)
        last = c

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
        c = cmd.upper()
        rel = cmd.islower()
        if c == "Z":
            out.append("z")
            last = "z"
            cx, cy, gx, gy = sx, sy, gsx, gsy
            continue
        n = _ARGS[c]
        a = [float(t) for t in toks[i : i + n]]
        i += n
        if c == "H":
            a, c = [a[0] if not rel else cx + a[0], cy], "L"
            rel = False
        elif c == "V":
            a, c = [cx, a[0] if not rel else cy + a[0]], "L"
            rel = False
        if c == "A":
            ex, ey = (cx + a[5], cy + a[6]) if rel else (a[5], a[6])
            nx, ny = _g(ex), _g(ey)
            # radii/end scale with the grid; rotation and the two flags never do
            flags = f" {round(a[2])} {int(a[3])} {int(a[4])} "
            s1, s2 = fmt([_g(a[0]), _g(a[1])]), fmt([nx - gx, ny - gy])
            out.append(("a" if last != "a" else " ") + s1 + flags + s2)
            last = "a"
            cx, cy, gx, gy = ex, ey, nx, ny
            continue
        pts = [
            (a[k] + (cx if rel else 0), a[k + 1] + (cy if rel else 0)) for k in range(0, len(a), 2)
        ]
        snapped = [(_g(x), _g(y)) for x, y in pts]
        if c == "M":
            (cx, cy), (gx, gy) = pts[0], snapped[0]
            sx, sy, gsx, gsy = cx, cy, gx, gy
            out.append("M" + fmt([gx, gy]))
            last = "M"
            cmd = "l" if rel else "L"
            continue
        vals = []
        for x, y in snapped:
            vals += [x - gx, y - gy]
        emit(c.lower(), vals)
        cx, cy = pts[-1]
        gx, gy = snapped[-1]
    return "".join(out)
