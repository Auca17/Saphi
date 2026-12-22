"""Color-aware rasterization of the procedural plant SVGs.

``saphi_art.raster`` produces a binary ink mask — enough for silhouette
IoU, but the growth/foliage checks need to tell *which* paint a pixel
came from (leaf vs flower vs fruit vs structure). This module reuses the
rasterizer's path math (``_flatten_path``, ``_transform``, ``_inside``,
``_regular``) and walks the element tree the same way, keeping the paint
color alongside every polygon. Cells are colored by last-painted wins —
the same order the SVG renders in.

The color grid is also rendered to a small deterministic PNG for the
golden snapshots: ``var(--token)`` paints resolve through a fixed
light-theme palette (the design tokens live in the app, and the goldens
are about the *drawing*, not the theme).
"""

import math
import xml.etree.ElementTree as ET

from saphi_art import raster

# Light-theme values for the token paints the SVGs use (static/css/tokens.css).
TOKEN_COLORS = {
    "var(--bed-edge)": "#E3D5C4",
    "var(--bed-line)": "#EFE7DC",
    "var(--forest)": "#1F4A34",
    "var(--soil)": "#7B5236",
    "var(--leaf)": "#3D7A4E",
    "var(--bed)": "#F1E9DE",
    "var(--pot)": "#B4643E",
    "var(--pot-soil)": "#C7A68C",
    "var(--bed-major)": "#DEC9B4",
}
BACKGROUND = "#FFFFFF"
SOIL_Y = 136  # saphi_art render.SY — the soil line in the 120x150 viewBox


def _walk(el, m, paint, fills, strokes):
    """``raster._walk`` clone that records the paint color per polygon."""
    tag = el.tag.split("}")[-1]
    if tag in ("title", "style", "defs", "text"):
        return
    m = raster._mul(m, raster._transform(el.get("transform")))
    fill = el.get("fill", paint[0])
    stroke = el.get("stroke", paint[1])
    sw = float(el.get("stroke-width", paint[2]))
    paint = (fill, stroke, sw)
    if tag in ("g", "svg", "a"):
        for ch in el:
            _walk(ch, m, paint, fills, strokes)
        return

    def emit(pts, closed=True):
        tpts = [raster._apply(m, px, py) for px, py in pts]
        if fill != "none":
            fills.append((fill, tpts))
        if stroke not in (None, "none") and len(tpts) > 1:
            strokes.append((stroke, tpts, sw))

    if tag == "path":
        for pts, closed in raster._flatten_path(el.get("d") or ""):
            if len(pts) > 1:
                tpts = [raster._apply(m, px, py) for px, py in pts]
                if fill != "none":
                    fills.append((fill, tpts if closed else tpts + [tpts[0]]))
                if stroke not in (None, "none"):
                    strokes.append((stroke, tpts, sw))
    elif tag == "circle":
        cx, cy, r = (float(el.get(a, 0)) for a in ("cx", "cy", "r"))
        if r:
            emit(raster._regular(cx, cy, r, r))
    elif tag == "ellipse":
        cx, cy = float(el.get("cx", 0)), float(el.get("cy", 0))
        rx, ry = float(el.get("rx", 0)), float(el.get("ry", 0))
        if rx and ry:
            emit(raster._regular(cx, cy, rx, ry))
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
            strokes.append((stroke, [raster._apply(m, *p) for p in pts], sw))


def color_grid(svg: str, width: int = 120, height: int = 150) -> list[list[str | None]]:
    """Rasterize an SVG into a per-cell paint grid (None = unpainted).

    Defaults to the plant viewBox's native 120x150 cells, so soil-line
    checks can compare cell rows against ``SOIL_Y`` directly.
    """
    root = ET.fromstring(svg)  # noqa: S314 - internally generated markup only
    vx, vy, vw, vh = (float(t) for t in (root.get("viewBox") or "0 0 120 150").split())
    sx, sy = width / vw, height / vh
    fills, strokes = [], []
    _walk(root, raster._IDENT, ("black", None, 1.0), fills, strokes)
    grid: list[list[str | None]] = [[None] * width for _ in range(height)]

    def px(x, y):
        return (x - vx) * sx, (y - vy) * sy

    def paint(color, gx, gy):
        grid[gy][gx] = TOKEN_COLORS.get(color, color)

    for color, poly in fills:
        p = [px(x, y) for x, y in poly]
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        x0, x1 = max(0, int(min(xs))), min(width - 1, int(max(xs)) + 1)
        y0, y1 = max(0, int(min(ys))), min(height - 1, int(max(ys)) + 1)
        for gy in range(y0, y1 + 1):
            for gx in range(x0, x1 + 1):
                if raster._inside(gx + 0.5, gy + 0.5, p):
                    paint(color, gx, gy)

    mean_scale = (sx + sy) / 2
    for color, pts, w in strokes:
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
                    if (gx + 0.5 - ax - t * dx) ** 2 + (gy + 0.5 - ay - t * dy) ** 2 <= r * r:
                        paint(color, gx, gy)
    return grid


def count_color(grid, *colors: str) -> int:
    """Cells painted with any of the given hex colors (case-insensitive)."""
    want = {c.lower() for c in colors}
    return sum(1 for row in grid for c in row if c and c.lower() in want)


def top_row(grid, *colors: str) -> int | None:
    """Topmost row painted with any of the colors, or None."""
    want = {c.lower() for c in colors}
    for y, row in enumerate(grid):
        if any(c and c.lower() in want for c in row):
            return y
    return None


def _rgb(hex_color: str) -> tuple[int, int, int]:
    return tuple(int(hex_color[i : i + 2], 16) for i in (1, 3, 5))


def to_png(grid, path):
    """Write the color grid as a PNG (unpainted cells = white)."""
    from PIL import Image

    h, w = len(grid), len(grid[0])
    img = Image.new("RGB", (w, h), BACKGROUND)
    px = img.load()
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c and c.startswith("#") and len(c) == 7:
                px[x, y] = _rgb(c)
            elif c:
                px[x, y] = (0, 0, 0)  # unknown paint must stand out, not blend in
    img.save(path)


def diff_png(a_grid, b_grid, path):
    """Write a diff image: matching cells faded, mismatches in red."""
    from PIL import Image

    h, w = len(a_grid), len(a_grid[0])
    img = Image.new("RGB", (w, h), BACKGROUND)
    px = img.load()
    for y in range(h):
        for x in range(w):
            if a_grid[y][x] == b_grid[y][x]:
                c = a_grid[y][x]
                if c and c.startswith("#") and len(c) == 7:
                    r, g, b = _rgb(c)
                    px[x, y] = (min(255, r + 140), min(255, g + 140), min(255, b + 140))
            else:
                px[x, y] = (255, 0, 0)
    img.save(path)


def grids_differ(a_grid, b_grid) -> int:
    """Number of cells whose paint differs between two same-size grids."""
    return sum(
        1
        for ra, rb in zip(a_grid, b_grid, strict=False)
        for ca, cb in zip(ra, rb, strict=False)
        if ca != cb
    )


def paint_overlap(a, b, tol: float = 30) -> float:
    """Share of the painted cells (either grid) that both paint in about the
    same color: 1.0 for the same drawing, near 0 for two that share neither
    shape nor paint."""

    def rgb(c):
        return tuple(int(c[i : i + 2], 16) for i in (1, 3, 5))

    either = same = 0
    for row_a, row_b in zip(a, b, strict=True):
        for ca, cb in zip(row_a, row_b, strict=True):
            if ca or cb:
                either += 1
                same += bool(ca and cb and math.dist(rgb(ca), rgb(cb)) < tol)
    return same / either if either else 0.0
