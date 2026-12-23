"""SVG → PNG for the postal. Pure Python + Pillow — no system libraries —
so it runs identically on Windows and Linux (Pillow reads the app's
woff2 webfonts directly). Reuses saphi_art.raster's affine matrix and
path-flattening helpers; antialiasing comes from a 2× supersample.
"""

import io
import math
import re
import xml.etree.ElementTree as ET
from functools import lru_cache

from django.conf import settings
from PIL import Image, ImageDraw, ImageFont

from saphi_art.raster import _apply, _flatten_path, _mul, _regular, _transform

SUPERSAMPLE = 2

_FONTS = {
    "figtree": "figtree-600-latin.woff2",
    "bricolage": "bricolage-grotesque-650-latin.woff2",
    "plex mono": "ibm-plex-mono-500-latin.woff2",
}
_FONT_FILES = {k: settings.BASE_DIR / "static" / "fonts" / v for k, v in _FONTS.items()}


@lru_cache(maxsize=64)
def _font(family: str, size: int) -> ImageFont.FreeTypeFont:
    name = family.strip("'\"").lower()
    key = next((k for k in _FONT_FILES if k in name), "figtree")
    return ImageFont.truetype(str(_FONT_FILES[key]), size=max(6, int(round(size))))


def _color(value: str | None, opacity: float = 1.0) -> tuple | None:
    """Parse a CSS color into (r, g, b, a)."""
    if not value:
        return None
    v = value.strip().lower()
    if v in ("none", "transparent"):
        return None
    a = opacity
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            r, g, b = (int(c * 2, 16) for c in h)
        elif len(h) in (6, 8):
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            if len(h) == 8:
                a *= int(h[6:8], 16) / 255
        else:
            return None
    elif v.startswith("rgb"):
        parts = [float(p) for p in re.findall(r"[-\d.]+", v)]
        if len(parts) < 3:
            return None
        r, g, b = parts[:3]
        if len(parts) == 4:
            a *= parts[3]
    elif v == "black":
        r, g, b = 0, 0, 0
    elif v == "white":
        r, g, b = 255, 255, 255
    elif v == "red":
        r, g, b = 255, 0, 0
    else:
        return None
    return (int(r), int(g), int(b), int(255 * max(0.0, min(1.0, a))))


def _f(v, default=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _bbox(points, pad=2.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (
        int(math.floor(min(xs) - pad)),
        int(math.floor(min(ys) - pad)),
        int(math.ceil(max(xs) + pad)),
        int(math.ceil(max(ys) + pad)),
    )


class _Painter:
    """Walks the SVG tree and draws shapes into an RGBA image.

    Semi-transparent fills go through a bbox-clipped overlay and
    alpha_composite so stacked rgba() layers blend correctly.
    """

    def __init__(self, img: Image.Image):
        self.img = img
        self.draw = ImageDraw.Draw(img)
        self.w, self.h = img.size

    def _clip(self, bbox):
        x0, y0, x1, y1 = bbox
        return (max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1))

    def _overlay(self, bbox):
        x0, y0, x1, y1 = self._clip(bbox)
        if x1 <= x0 or y1 <= y0:
            return None, None, None
        ov = Image.new("RGBA", (x1 - x0, y1 - y0))
        return ov, ImageDraw.Draw(ov), (x0, y0)

    def _commit(self, ov, origin):
        x0, y0 = origin
        region = self.img.crop((x0, y0, x0 + ov.width, y0 + ov.height))
        self.img.paste(Image.alpha_composite(region, ov), (x0, y0))

    def polygon(self, points, fill):
        if len(points) < 3:
            return
        ov, od, origin = self._overlay(_bbox(points))
        if od is None:
            return
        od.polygon([(x - origin[0], y - origin[1]) for x, y in points], fill=fill)
        self._commit(ov, origin)

    def stroke_line(self, points, color, width):
        if len(points) < 2:
            return
        ov, od, origin = self._overlay(_bbox(points, pad=width))
        if od is None:
            return
        if len(set(points)) == 1:  # "l0 0" with round caps: how canopies are dotted
            x, y, r = points[0][0] - origin[0], points[0][1] - origin[1], width / 2
            od.ellipse((x - r, y - r, x + r, y + r), fill=color)
            self._commit(ov, origin)
            return
        od.line(
            [(x - origin[0], y - origin[1]) for x, y in points],
            fill=color,
            width=max(1, int(round(width))),
            joint="curve",
        )
        self._commit(ov, origin)

    def text(self, pos, content, font, fill, anchor, stroke_width=0, stroke_fill=None):
        # measure first, then draw on the clipped overlay
        tb = self.draw.textbbox(pos, content, font=font, anchor=anchor)
        pad = 2 + (stroke_width or 0)
        ov, od, origin = self._overlay(
            (
                int(tb[0] - pad),
                int(tb[1] - pad),
                int(tb[2] + pad) + 1,
                int(tb[3] + pad) + 1,
            )
        )
        if od is None:
            return
        od.text(
            (pos[0] - origin[0], pos[1] - origin[1]),
            content,
            font=font,
            fill=fill,
            anchor=anchor,
            stroke_width=int(stroke_width),
            stroke_fill=stroke_fill,
        )
        self._commit(ov, origin)


_SKIP = {"style", "defs", "title", "desc", "metadata", "clippath"}
_ANCHOR = {"start": "ls", "middle": "ms", "end": "rs"}


def _scale_of(m) -> float:
    """Uniform-ish scale factor of an affine matrix (for font/stroke sizes)."""
    return math.hypot(m[0], m[1])


def _paint(el, parent: dict) -> dict:
    """Cascading paint state: fill/stroke/font inherit like the DOM."""
    st = dict(parent)
    for k in ("fill", "stroke", "stroke-width", "font-size", "font-family"):
        v = el.get(k)
        if v is not None:
            st[k] = v
    for k in ("opacity", "fill-opacity", "stroke-opacity"):
        v = el.get(k)
        if v is not None:
            st[k] = float(v)
        elif k == "opacity":
            st[k] = 1.0
    return st


def _walk(el, m, st, painter):
    tag = el.tag.split("}")[-1]
    if tag in _SKIP:
        return
    st = _paint(el, st)
    local = _mul(m, _transform(el.get("transform")))

    if tag in ("svg", "g", "symbol", "a"):
        if tag == "svg" and el.get("viewBox"):
            vx, vy, vw, vh = (float(v) for v in el.get("viewBox").split())
            w, h = _f(el.get("width")), _f(el.get("height"))
            x, y = _f(el.get("x")), _f(el.get("y"))
            if w and h and vw and vh:
                local = _mul(local, (w / vw, 0, 0, h / vh, x - vx * w / vw, y - vy * h / vh))
            else:  # root svg: attrs already baked into m
                local = _mul(local, (1, 0, 0, 1, x - vx, y - vy))
        for ch in el:
            _walk(ch, local, st, painter)
        return

    op = st.get("opacity", 1.0)
    fill = _color(st.get("fill"), op * st.get("fill-opacity", 1.0))
    stroke = _color(st.get("stroke"), op * st.get("stroke-opacity", 1.0))
    sw = _f(st.get("stroke-width"), 1.0) * _scale_of(local)

    if tag == "path" and el.get("d"):
        for sub, closed in _flatten_path(el.get("d")):
            pts = [_apply(local, x, y) for x, y in sub]
            if fill:
                painter.polygon(pts + [pts[0]], fill)
            if stroke:
                painter.stroke_line(pts + ([pts[0]] if closed else []), stroke, sw)
    elif tag in ("polygon", "polyline") and el.get("points"):
        pts = [_apply(local, x, y) for x, y in _point_pairs(el.get("points"))]
        if tag == "polygon" and fill:
            painter.polygon(pts, fill)
        if stroke:
            painter.stroke_line(pts + ([pts[0]] if tag == "polygon" else []), stroke, sw)
    elif tag in ("rect", "circle", "ellipse"):
        pts = _shape_points(tag, el, local)
        if fill and len(pts) >= 3:
            painter.polygon(pts, fill)
        if stroke and len(pts) >= 2:
            painter.stroke_line(pts + [pts[0]], stroke, sw)
    elif tag == "line":
        p1 = _apply(local, _f(el.get("x1")), _f(el.get("y1")))
        p2 = _apply(local, _f(el.get("x2")), _f(el.get("y2")))
        if stroke:
            painter.stroke_line([p1, p2], stroke, sw)
    elif tag == "text" and (el.text or "").strip():
        _draw_text(el, local, st, painter)


def _point_pairs(raw: str):
    nums = [float(v) for v in re.findall(r"-?[\d.]+", raw)]
    return zip(nums[::2], nums[1::2], strict=False)


def _shape_points(tag, el, m):
    """Rect/circle/ellipse → approximating polygon in pixel space."""
    if tag == "rect":
        x, y, w, h = (_f(el.get(k)) for k in ("x", "y", "width", "height"))
        rx = min(_f(el.get("rx")), w / 2, h / 2)
        if w <= 0 or h <= 0:
            return []
        pts = []
        if rx > 0:
            for cx, cy, a0 in (
                (x + w - rx, y + rx, -90),
                (x + w - rx, y + h - rx, 0),
                (x + rx, y + h - rx, 90),
                (x + rx, y + rx, 180),
            ):
                pts += [
                    (
                        cx + rx * math.cos(math.radians(a0 + i * 22.5)),
                        cy + rx * math.sin(math.radians(a0 + i * 22.5)),
                    )
                    for i in range(5)
                ]
        else:
            pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        return [_apply(m, px, py) for px, py in pts]
    if tag == "circle":
        cx, cy, r = _f(el.get("cx")), _f(el.get("cy")), _f(el.get("r"))
        return [_apply(m, x, y) for x, y in _regular(cx, cy, r, r, 28)]
    cx, cy = _f(el.get("cx")), _f(el.get("cy"))
    rx, ry = _f(el.get("rx")), _f(el.get("ry"))
    return [_apply(m, x, y) for x, y in _regular(cx, cy, rx, ry, 28)]


def _draw_text(el, m, st, painter):
    content = el.text.strip()
    sc = _scale_of(m)
    x, y = _apply(m, _f(el.get("x")), _f(el.get("y")))
    size = _f(st.get("font-size"), 12) * sc
    font = _font(st.get("font-family", "figtree"), size)
    fill = _color(st.get("fill"), st.get("opacity", 1.0))
    stroke = _color(st.get("stroke"), st.get("opacity", 1.0))
    sw = _f(st.get("stroke-width"), 0) * sc if stroke else 0
    anchor = _ANCHOR.get(el.get("text-anchor", "start"), "ls")
    if fill:
        painter.text((x, y), content, font, fill, anchor, sw, stroke)


def svg_to_png(svg: str, *, supersample: int = SUPERSAMPLE) -> bytes:
    """Rasterize a self-contained SVG string to PNG bytes."""
    root = ET.fromstring(svg)  # noqa: S314 — input is our own server-rendered SVG, never user data
    out_w = int(_f(root.get("width")) or _f(root.get("viewBox", "0 0 0 0").split()[2]))
    out_h = int(_f(root.get("height")) or _f(root.get("viewBox", "0 0 0 0").split()[3]))
    vx, vy, vw, vh = (float(v) for v in root.get("viewBox", "0 0 0 0").split())
    ss = supersample
    img = Image.new("RGBA", (out_w * ss, out_h * ss), (0, 0, 0, 0))
    m0 = (
        out_w * ss / vw,
        0,
        0,
        out_h * ss / vh,
        -vx * out_w * ss / vw,
        -vy * out_h * ss / vh,
    )
    state = {
        "fill": "#000",
        "stroke": "none",
        "stroke-width": "1",
        "opacity": 1.0,
        "fill-opacity": 1.0,
        "stroke-opacity": 1.0,
        "font-size": "16",
        "font-family": "figtree",
    }
    painter = _Painter(img)
    for ch in root:
        _walk(ch, m0, state, painter)
    if ss != 1:
        img = img.resize((out_w, out_h), Image.LANCZOS)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()
