"""Reusable drawing parts: leaf, flower and fruit shapes.

Everything is drawn in a local frame (base/point at 0,0, growing along -Y)
and placed with a single translate+rotate+scale transform, so paths stay
short constants and rendered SVGs stay small.
"""

import math

N = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731 - compact formatter

LEAF_PATHS = {
    "needle": "M-1 0Q-.9-7 0-14Q.9-7 1 0Z",
    "linear": "M-1.3 0Q-1.8-8 0-17Q1.8-8 1.3 0Z",
    "lanceolate": "M0 0C-3-3-4-9 0-14C4-9 3-3 0 0Z",
    "ovate": "M0 0C-4-1-6-6-3-11Q-1.5-14 0-14Q1.5-14 3-11C6-6 4-1 0 0Z",
    "ovate-serrate": "M0 0-4-2-2.6-4-5-6-3-8-4.4-10-1.5-13 0-14 1.5-13 4.4-10 3-8 5-6 2.6-4 4-2Z",
    "round": "M0-1C-6-1-8-7-4-11Q0-15 4-11C8-7 6-1 0-1Z",
    "lobed": "M0 0-2-3-7-4-4-7-8-10-3-10-4-14-1-11 0-15 1-11 4-14 3-10 8-10 4-7 7-4 2-3Z",
    "strap": "M-1.6 0C-2.2-8-1.8-16 0-23 1.8-16 2.2-8 1.6 0Z",
    # tomato: compound leaf outline, two leaflet pairs and a terminal one
    "compound": "M0 0Q-1-3-1-5-6-3-7-7-3-9-1-7L-1-11Q-5-11-6-14-2-16 0-13-3-17 0-21 3-17 0-13"
    " 2-16 6-14 5-11 1-11L1-7Q3-9 7-7 6-3 1-5 1-3 0 0Z",
}
_OVATE = LEAF_PATHS["ovate"]


def _pinnate(color: str) -> str:
    d = ""
    for y in (4, 8, 12, 16):  # leaflet pairs along the rachis
        d += f"M0 {-y} -4.5 {-y - 2.5} 0 {-y - 5}Z"
        d += f"M0 {-y} 4.5 {-y - 2.5} 0 {-y - 5}Z"
    return (
        f'<path d="M0 0V-20" stroke="{color}" fill="none" stroke-width="1"/>'
        f'<path d="{d}M0-20-3-22 0-25 3-22Z" fill="{color}"/>'
    )


def _trifoliate(color: str) -> str:
    leaflets = "".join(
        f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="3.4" ry="2.5" '
        f'transform="rotate({a} {N(x)} {N(y)})"/>'
        for x, y, a in ((-2.6, -5.4, -35), (2.6, -5.4, 35), (0, -6.4, 0))
    )
    return (
        f'<path d="M0 0-2-4M0 0 2-4M0 0 0-6" stroke="{color}" fill="none" stroke-width=".8"/>'
        f'<g fill="{color}">{leaflets}</g>'
    )


def _feathery(color: str) -> str:
    d = "M0 0V-18" + "".join(
        f"M0{y}-{w}{y - 3}M0{y} {w}{y - 3}" for y, w in ((-3, 3), (-7, 3), (-11, 2.4), (-14, 1.8))
    )
    return f'<path d="{d}" stroke="{color}" fill="none" stroke-width=".9"/>'


_COMPOSITE = {"pinnate": _pinnate, "trifoliate": _trifoliate, "feathery": _feathery}


def shade(hex_color: str, k: float) -> str:
    """Darken (k < 1) or lighten toward white (k > 1) a #RRGGBB color."""
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    if k <= 1:
        out = [round(c * k) for c in rgb]
    else:
        out = [round(c + (255 - c) * (k - 1)) for c in rgb]
    return "#{:02X}{:02X}{:02X}".format(*out)


def mass(color: str, lumps, cls: str = "", k: float = 0.78) -> str:
    """Two-tone foliage mass lit from the upper left.

    ``lumps`` are (cx, cy, rx, ry) ellipses. The shade layer is drawn
    first, then the lit layer nudged up-left and slightly smaller, so each
    lump keeps a darker crescent on its lower-right side.
    """
    dark = "".join(
        f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="{N(rx)}" ry="{N(ry)}"/>' for x, y, rx, ry in lumps
    )
    lit = "".join(
        f'<ellipse cx="{N(x - rx * 0.14)}" cy="{N(y - ry * 0.18)}" rx="{N(rx * 0.84)}" '
        f'ry="{N(ry * 0.8)}"/>'
        for x, y, rx, ry in lumps
    )
    c = f' class="{cls}"' if cls else ""
    return f'<g{c}><g fill="{shade(color, k)}">{dark}</g><g fill="{color}">{lit}</g></g>'


def limbs(color: str, *specs) -> str:
    """Tapered woody limbs as one filled path, so wood sits under the crown.

    Each spec is (x0, y0, x1, y1, w0, w1[, bend]): base, tip, the widths at
    both ends and a sideways bow of the midpoint.
    """
    d = ""
    for x0, y0, x1, y1, w0, w1, *rest in specs:
        bend = rest[0] if rest else 0
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        mx, my = (x0 + x1) / 2 + nx * bend, (y0 + y1) / 2 + ny * bend
        a, b = w0 / 2, w1 / 2
        m = (a + b) / 2
        d += (
            f"M{N(x0 + nx * a)} {N(y0 + ny * a)}Q{N(mx + nx * m)} {N(my + ny * m)} "
            f"{N(x1 + nx * b)} {N(y1 + ny * b)}L{N(x1 - nx * b)} {N(y1 - ny * b)}"
            f"Q{N(mx - nx * m)} {N(my - ny * m)} {N(x0 - nx * a)} {N(y0 - ny * a)}Z"
        )
    return f'<path d="{d}" fill="{color}"/>'


def leaf(shape: str, color: str, x: float, y: float, ang: float, s: float) -> str:
    """One leaf of ``shape`` with its base at (x, y)."""
    tr = f'transform="translate({N(x)} {N(y)})rotate({N(ang)})scale({N(s)})"'
    if shape in _COMPOSITE:
        return f"<g {tr}>{_COMPOSITE[shape](color)}</g>"
    return f'<path d="{LEAF_PATHS[shape]}" fill="{color}" {tr}/>'


def _dots(points, r, color):
    return "".join(f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(r)}"/>' for x, y in points)


def flower(shape: str, color: str, x: float, y: float, s: float) -> str:
    """One flower/inflorescence centered at (x, y), ~14 units across at s=1."""
    if shape == "none":
        return ""
    tr = f'transform="translate({N(x)} {N(y)})scale({N(s)})"'
    if shape == "spike":
        body = _dots([(0, -2), (0, -6), (0, -10), (0, -13.5)], 0, color)
        body = (
            '<circle cy="-2" r="2.6"/><circle cy="-6" r="2.2"/>'
            '<circle cy="-10" r="1.8"/><circle cy="-13.5" r="1.4"/>'
        )
    elif shape == "whorl":
        body = _dots([(-3, -4), (3, -4), (0, -5.5), (-2.4, -9), (2.4, -9), (0, -10.5)], 1.7, color)
    elif shape == "umbel":
        tips = [(-8, -11), (-4, -13), (0, -14), (4, -13), (8, -11)]
        spokes = "".join(f"M0 -6 {N(tx)} {N(ty)}" for tx, ty in tips)
        body = f'<path d="{spokes}" stroke="{color}" fill="none" stroke-width=".9"/>' + _dots(
            tips, 1.8, color
        )
    elif shape == "globe":
        ring = [(5 * math.cos(a), 5 * math.sin(a)) for a in (i * math.pi / 4 for i in range(8))]
        body = _dots(ring + [(0, 0)], 1.7, color)
    elif shape == "mophead":
        body = (
            '<circle cy="-4" r="4.6"/><circle cx="-5" cy="-3" r="3.9"/>'
            '<circle cx="5" cy="-3" r="3.9"/><circle cx="-2.4" cy="-8" r="3.4"/>'
            '<circle cx="2.4" cy="-8" r="3.4"/><circle cy="-10" r="2.6"/>'
        )
    elif shape == "cup":
        body = (
            '<path d="M-5-8C-7-2-4 2 0 2 4 2 7-2 5-8L3-5 1.6-8 0-5-1.6-8-3-5Z"/>'
            '<circle cy="-4" r="1.3" fill="#6B5A34"/>'
        )
    elif shape == "trumpet":  # squash flower: narrow tube flaring to a 5-lobe rim
        body = (
            '<path d="M-2.5 0C-3-3-2.5-6-2-7.5L-8-12-3-10.5 0-13.5 3-10.5 8-12 '
            '2-7.5C2.5-6 3-3 2.5 0Z"/>'
            '<circle cy="-8" r="1.1" fill="#8A6A28"/>'
        )
    elif shape == "curved-spike":  # salvia: purple dots on a curving wand, white tips
        pts = [(0, -2), (0.5, -6), (1.4, -10), (2.8, -13.5), (4.6, -16.5)]
        body = (
            '<path d="M0 0Q2-8 4.6-16.5" stroke="'
            + color
            + '" fill="none" stroke-width=".9"/>'
            + _dots(pts, 1.9, color)
            + _dots([(4.6, -18.6), (6.6, -16.2)], 1.3, "#F0EDE6")
        )
    elif shape == "star":
        body = (
            '<path d="M0-8.5 1.9-2.9 7.8-2.6 3 1.5 4.8 7-0 3.4-4.8 7-3 1.5-7.8-2.6-1.9-2.9Z"/>'
            '<circle cy="-.5" r="1.2" fill="#6B5A34"/>'
        )
    elif shape == "complex":
        rays = "".join(
            f"M0 0 {8 * math.cos(a):.1f} {8 * math.sin(a):.1f}"
            for a in (i * math.pi / 5 for i in range(10))
        )
        body = (
            f'<path d="{rays}" stroke="{color}" fill="none" stroke-width="1.2"/>'
            f'<circle r="3" fill="#F0EDE6"/>'
            + _dots([(-1.2, -2), (1.2, -2), (0, -3.4)], 0.9, color)
        )
    elif shape == "pea":
        body = (
            f'<path d="M0-7C-4.5-7-6-3-4-.5Q0 2 4-.5C6-3 4.5-7 0-7Z"/>'
            f'<path d="M-2 0Q0 3 2 0" stroke="{color}" fill="none" stroke-width="1.4"/>'
        )
    elif shape == "raceme":
        pts = [(-2.5, 3), (2.5, 4.5), (-2, 7.5), (1.8, 9.5), (0, 12)]
        body = f'<path d="M0 0 0 12" stroke="{color}" fill="none" stroke-width=".9"/>' + _dots(
            pts, 2, color
        )
    elif shape == "plume":
        d = "M0 0V-18" + "".join(
            f"M0{y}-{w}{y - 2.5}M0{y} {w}{y - 2.5}"
            for y, w in ((-4, 4), (-8, 4), (-12, 3), (-15, 2))
        )
        body = f'<path d="{d}" stroke="{color}" fill="none" stroke-width=".9"/>'
    elif shape == "tassel":
        d = "M0 0-4-10M0 0 0-13M0 0 4-10"
        tips = [(-4, -10), (0, -13), (4, -10)]
        body = f'<path d="{d}" stroke="{color}" fill="none" stroke-width="1"/>' + _dots(
            tips, 1.3, color
        )
    else:
        raise ValueError(f"unknown flower shape: {shape}")
    return f'<g fill="{color}" {tr}>{body}</g>'


def fruit(shape: str, color: str, x: float, y: float, s: float, ang: float = 0) -> str:
    """One fruit/harvest marker centered at (x, y), optionally rotated."""
    if shape == "none":
        return ""
    tr = f'transform="translate({N(x)} {N(y)})rotate({N(ang)})scale({N(s)})"'
    if shape == "round":
        body = f'<circle r="4.6"/><path d="M0-4.6V-7" stroke="{color}" fill="none"/>'
    elif shape == "blocky":
        body = (
            '<rect x="-4.6" y="-6" width="9.2" height="11" rx="3"/>'
            '<path d="M-1.6-4V4M1.6-4V4" stroke="rgba(0,0,0,.18)" fill="none"/>'
        )
    elif shape == "elongated":
        body = '<ellipse rx="4" ry="8" transform="rotate(-18)"/>'
    elif shape == "ear":
        body = (
            f'<path d="M-3.4-9C-5-4-4.4 2 0 3.4 4.4 2 5-4 3.4-9Z" fill="{color}"/>'
            f'<ellipse cy="-2.6" rx="2.2" ry="5.6" fill="#E8C95E"/>'
            '<path d="M-1-8.6q-2-3-4.4-3.8M.6-8.8q.8-3.4 3-4.6" stroke="#C9A86A" '
            'fill="none" stroke-width=".9"/>'
        )
    elif shape == "pod":
        body = '<path d="M-1.6-9C-2.6-4-2 2 0 4.4 2 2 2.6-4 1.6-9Z"/>'
    elif shape == "berry":
        body = '<path d="M0-5C-4-7-7-3.6-5 .4Q-2.8 4 0 6.4 2.8 4 5 .4C7-3.6 4-7 0-5Z"/>' + _dots(
            [(-2.4, -1), (2.4, -1), (0, 2)], 0.55, "#F5E9D0"
        )
    elif shape == "capsule":
        body = _dots([(-2.5, -2), (2.5, -2), (0, -5), (0, 1)], 1.8, color)
    elif shape == "dry-spike":
        return flower("spike", color, x, y, s)
    elif shape == "bulb-shoulder":
        body = '<path d="M-7 0A7 4.4 0 0 1 7 0Z"/>'
    elif shape == "root-shoulder":
        body = '<path d="M-3.4 0Q-3.4-4.5 0-5.5 3.4-4.5 3.4 0Z"/>'
    elif shape == "runner":
        body = (
            f'<path d="M0 0Q8 2 14 6" stroke="{color}" fill="none" stroke-width="1.2"/>'
            f'<circle cx="14" cy="6" r="2.2"/>'
        )
    else:
        raise ValueError(f"unknown fruit shape: {shape}")
    return f'<g fill="{color}" {tr}>{body}</g>'
