"""Coarse silhouette rasterizer for the procedural plant SVGs.

Supports exactly the SVG subset ``plant_svg`` emits: ``path``/``circle``/
``ellipse``/``rect``/``line``/``g`` elements, translate/rotate/scale
transforms, inherited fills and stroked outlines. Curves and arcs are
flattened to polylines, fills use even-odd scanline rules and strokes
become thick segments. The output is a small boolean grid.

Why hand-rolled: cairosvg/resvg need system libraries that are painful on
Windows, and the test only needs a silhouette — not a pretty picture.
"""

import math
import re
import xml.etree.ElementTree as ET

TAU = math.tau

# 2x3 affine matrix (a, b, c, d, e, f): x' = a*x + c*y + e, y' = b*x + d*y + f
_IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

_TOKEN = re.compile(r"[AaCcHhLlMmQqVvZz]|-?\d*\.?\d+(?:[eE][+-]?\d+)?")
_ARGC = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "A": 7, "Z": 0}


def _mul(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, ell = n
    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * ell + e,
        b * k + d * ell + f,
    )


def _apply(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def _transform(spec: str | None):
    m = _IDENT
    for name, args in re.findall(r"(translate|scale|rotate|matrix)\(([^)]*)\)", spec or ""):
        v = [float(t) for t in re.split(r"[\s,]+", args.strip()) if t]
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            rad = math.radians(v[0])
            co, si = math.cos(rad), math.sin(rad)
            r = (co, si, -si, co, 0, 0)
            if len(v) > 2:
                cx, cy = v[1], v[2]
                t = _mul(_mul((1, 0, 0, 1, cx, cy), r), (1, 0, 0, 1, -cx, -cy))
            else:
                t = r
        else:
            t = tuple(v)
        m = _mul(m, t)
    return m


# --- Path flattening ----------------------------------------------------------


def _angle(ux, uy, vx, vy):
    """Signed angle from (ux,uy) to (vx,vy)."""
    d = math.hypot(ux, uy) * math.hypot(vx, vy)
    c = max(-1.0, min(1.0, (ux * vx + uy * vy) / d))
    return math.acos(c) if ux * vy - uy * vx >= 0 else -math.acos(c)


def _arc_pts(x1, y1, rx, ry, phi, laf, sf, x2, y2):
    """Flatten an SVG elliptical arc (endpoint -> center parametrization)."""
    if not rx or not ry or (x1 == x2 and y1 == y2):
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    co, si = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = co * dx + si * dy, -si * dx + co * dy
    lam = x1p**2 / rx**2 + y1p**2 / ry**2
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx * rx * ry * ry - rx * rx * y1p**2 - ry * ry * x1p**2
    den = rx * rx * y1p**2 + ry * ry * x1p**2
    sq = math.sqrt(max(0.0, num / den)) if den else 0.0
    if laf == sf:
        sq = -sq
    cxp, cyp = sq * rx * y1p / ry, -sq * ry * x1p / rx
    cx, cy = co * cxp - si * cyp + (x1 + x2) / 2, si * cxp + co * cyp + (y1 + y2) / 2
    th1 = _angle(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = _angle((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sf and dth > 0:
        dth -= TAU
    if sf and dth < 0:
        dth += TAU
    n = max(4, int(abs(dth) / (math.pi / 8)) + 1)
    return [
        (
            co * rx * math.cos(th1 + dth * k / n) - si * ry * math.sin(th1 + dth * k / n) + cx,
            si * rx * math.cos(th1 + dth * k / n) + co * ry * math.sin(th1 + dth * k / n) + cy,
        )
        for k in range(1, n + 1)
    ]


def _flatten_path(d: str):
    """Parse a path ``d`` into [(points, closed), ...] in user units."""
    toks = _TOKEN.findall(d)
    subpaths, pts = [], []
    i, cmd = 0, ""
    x = y = x0 = y0 = 0.0

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    def push(closed):
        nonlocal pts
        if pts:
            subpaths.append((pts, closed))
        pts = []

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
        c = cmd.upper()
        rel = cmd.islower()
        if c == "Z":
            push(True)
            x, y = x0, y0
            continue
        if c == "M":
            push(False)
            nx, ny = num(), num()
            x, y = (x + nx, y + ny) if rel else (nx, ny)
            x0, y0 = x, y
            pts = [(x, y)]
            cmd = "l" if rel else "L"  # implicit coords after M are lines
            continue
        if c == "L":
            nx, ny = num(), num()
            x, y = (x + nx, y + ny) if rel else (nx, ny)
            pts.append((x, y))
        elif c == "H":
            nx = num()
            x = x + nx if rel else nx
            pts.append((x, y))
        elif c == "V":
            ny = num()
            y = y + ny if rel else ny
            pts.append((x, y))
        elif c == "C":
            x1, y1, x2, y2, nx, ny = (num() for _ in range(6))
            if rel:
                x1, y1, x2, y2, nx, ny = x + x1, y + y1, x + x2, y + y2, x + nx, y + ny
            for k in range(1, 9):
                t = k / 8
                mt = 1 - t
                pts.append(
                    (
                        mt**3 * x + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t**3 * nx,
                        mt**3 * y + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t**3 * ny,
                    )
                )
            x, y = nx, ny
        elif c == "Q":
            x1, y1, nx, ny = (num() for _ in range(4))
            if rel:
                x1, y1, nx, ny = x + x1, y + y1, x + nx, y + ny
            for k in range(1, 9):
                t = k / 8
                mt = 1 - t
                pts.append(
                    (
                        mt * mt * x + 2 * mt * t * x1 + t * t * nx,
                        mt * mt * y + 2 * mt * t * y1 + t * t * ny,
                    )
                )
            x, y = nx, ny
        elif c == "A":
            rx, ry, rot, laf, sf, nx, ny = (num() for _ in range(7))
            if rel:
                nx, ny = x + nx, y + ny
            pts.extend(_arc_pts(x, y, rx, ry, math.radians(rot), int(laf), int(sf), nx, ny))
            x, y = nx, ny
        else:
            i += _ARGC.get(c, 0)  # unknown command: skip its args
    push(False)
    return subpaths


# --- Element walking -----------------------------------------------------------


def _regular(cx, cy, rx, ry, n=18):
    return [(cx + rx * math.cos(k * TAU / n), cy + ry * math.sin(k * TAU / n)) for k in range(n)]


def _walk(el, m, paint, fills, strokes):
    tag = el.tag.split("}")[-1]
    if tag in ("title", "style", "defs", "text"):
        return
    m = _mul(m, _transform(el.get("transform")))
    fill = el.get("fill", paint[0])
    stroke = el.get("stroke", paint[1])
    sw = float(el.get("stroke-width", paint[2]))
    paint = (fill, stroke, sw)
    if tag in ("g", "svg", "a"):
        for ch in el:
            _walk(ch, m, paint, fills, strokes)
        return

    def emit(pts, closed=True):
        tpts = [_apply(m, px, py) for px, py in pts]
        if fill != "none":
            fills.append(tpts)
        if stroke not in (None, "none") and len(tpts) > 1:
            strokes.append((tpts if closed else tpts, sw))

    if tag == "path":
        for pts, closed in _flatten_path(el.get("d") or ""):
            if len(pts) > 1:
                tpts = [_apply(m, px, py) for px, py in pts]
                if fill != "none":  # SVG fills open subpaths as if closed
                    fills.append(tpts if closed else tpts + [tpts[0]])
                if stroke not in (None, "none"):
                    strokes.append((tpts, sw))
    elif tag == "circle":
        cx, cy, r = float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0))
        if r:
            emit(_regular(cx, cy, r, r))
    elif tag == "ellipse":
        cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
        rx, ry = float(el.get("rx", 0)), float(el.get("ry", 0))
        if rx and ry:
            emit(_regular(cx, cy, rx, ry))
    elif tag == "rect":
        x, y = float(el.get("x", 0)), float(el.get("y", 0))
        w, h = float(el.get("width", 0)), float(el.get("height", 0))
        if w and h:
            emit([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
    elif tag == "line":
        pts = [
            (float(el.get("x1", 0)), float(el.get("y1", 0))),
            (float(el.get("x2", 0)), float(el.get("y2", 0))),
        ]
        if stroke not in (None, "none"):
            strokes.append(([_apply(m, *p) for p in pts], sw))


# --- Rasterization --------------------------------------------------------------


def _inside(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def rasterize(svg: str, width: int = 48, height: int = 60) -> list[list[int]]:
    """Rasterize an SVG string into a ``width``×``height`` ink mask (0/1)."""
    root = ET.fromstring(svg)  # noqa: S314 - internally generated markup only
    vx, vy, vw, vh = (float(t) for t in (root.get("viewBox") or "0 0 120 150").split())
    sx, sy = width / vw, height / vh
    fills, strokes = [], []
    _walk(root, _IDENT, ("black", None, 1.0), fills, strokes)
    grid = [[0] * width for _ in range(height)]

    def px(x, y):
        return (x - vx) * sx, (y - vy) * sy

    for poly in fills:
        p = [px(x, y) for x, y in poly]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        x0, x1 = max(0, int(min(xs))), min(width - 1, int(max(xs)) + 1)
        y0, y1 = max(0, int(min(ys))), min(height - 1, int(max(ys)) + 1)
        for gy in range(y0, y1 + 1):
            for gx in range(x0, x1 + 1):
                if _inside(gx + 0.5, gy + 0.5, p):
                    grid[gy][gx] = 1

    mean_scale = (sx + sy) / 2
    for pts, w in strokes:
        p = [px(x, y) for x, y in pts]
        r = w * mean_scale / 2
        for (ax, ay), (bx, by) in zip(p, p[1:], strict=False):
            x0 = max(0, int(min(ax, bx) - r))
            x1 = min(width - 1, int(max(ax, bx) + r) + 1)
            y0 = max(0, int(min(ay, by) - r))
            y1 = min(height - 1, int(max(ay, by) + r) + 1)
            dx, dy = bx - ax, by - ay
            ll = dx * dx + dy * dy or 1e-9
            for gy in range(y0, y1 + 1):
                for gx in range(x0, x1 + 1):
                    t = max(0.0, min(1.0, ((gx + 0.5 - ax) * dx + (gy + 0.5 - ay) * dy) / ll))
                    if math.hypot(gx + 0.5 - ax - t * dx, gy + 0.5 - ay - t * dy) <= r:
                        grid[gy][gx] = 1
    return grid


# --- Mask metrics ---------------------------------------------------------------


def ink_count(mask) -> int:
    return sum(sum(row) for row in mask)


def bbox(mask):
    """(x0, y0, x1, y1) of the inked region, or None if empty."""
    xs, ys = [], []
    for y, row in enumerate(mask):
        for x, v in enumerate(row):
            if v:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def iou(a, b) -> float:
    """Intersection over union of two same-size masks."""
    inter = union = 0
    for ra, rb in zip(a, b, strict=False):
        for va, vb in zip(ra, rb, strict=False):
            inter += va and vb
            union += va or vb
    return inter / union if union else 1.0


def ascii_art(mask) -> str:
    """Debug helper: render a mask as text (used in test failure output)."""
    return "\n".join("".join("#" if v else "." for v in row) for row in mask)
