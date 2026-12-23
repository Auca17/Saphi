"""The ground of a plan seen from above: the bed with its thin edge, minus the
corners that are not part of the plot, plus what covers it (pool, patio,
path, house, planter), and the pots standing on it.

Shared by the thumbnails (miniplan.py) and the shared plan and postal
(apps/share/render.py). static/js/sandbox.js draws the same thing while it is
being edited. Only flat fills and lines: the postal's PNG rasterizer stays
simple and a page with many thumbnails stays light. Colors are CSS variables
(--bed, --dirt, --water... in tokens.css).
"""

import math

from saphi_rules import terrain_outline


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def outline_loops(space, zones) -> list:
    """The plot's edge: one list of corner points per piece."""
    return terrain_outline(space.width_cm, space.length_cm, [z for z in zones if z.kind == "out"])


def _soft_path(loops, r: float) -> str:
    """The outline with its corners rounded, like the cards around it."""

    def near(x, y, ax, ay):
        d = math.hypot(ax - x, ay - y) or 1
        k = min(r, d / 2) / d
        return f"{_n(x + (ax - x) * k)} {_n(y + (ay - y) * k)}"

    out = ""
    for loop in loops:
        for i, (x, y) in enumerate(loop):
            out += "L" if i else "M"
            out += near(x, y, *loop[i - 1]) + f"Q{_n(x)} {_n(y)} "
            out += near(x, y, *loop[(i + 1) % len(loop)])
        out += "Z" if loop else ""
    return out


def pot_svg(pl, w: float, h: float, rim: float) -> str:
    """The pot as a marked rim in the plant's proportions, centred on 0,0;
    `potSVG` in static/js/sandbox.js draws the same one."""
    f = max(1, pl.pot_diameter_cm / max(w, h))
    w, h = w * f - rim, h * f - rim
    paint = f'fill="var(--pot-soil)" stroke="var(--pot)" stroke-width="{_n(rim)}"/>'
    if pl.pot_round:
        return f'<ellipse cx="0" cy="0" rx="{_n(w / 2)}" ry="{_n(h / 2)}" {paint}'
    return (
        f'<rect x="{_n(-w / 2)}" y="{_n(-h / 2)}" width="{_n(w)}" height="{_n(h)}"'
        f' rx="{_n(min(w, h) * 0.14)}" {paint}'
    )


def _box(z, inset: float = 0.0, radius: float = 0.0) -> str:
    w, h = max(z.width_cm - 2 * inset, 0.1), max(z.length_cm - 2 * inset, 0.1)
    if z.round:
        return (
            f'<ellipse cx="{_n(z.x_cm + z.width_cm / 2)}" cy="{_n(z.y_cm + z.length_cm / 2)}"'
            f' rx="{_n(w / 2)}" ry="{_n(h / 2)}"'
        )
    return (
        f'<rect x="{_n(z.x_cm + inset)}" y="{_n(z.y_cm + inset)}" width="{_n(w)}"'
        f' height="{_n(h)}" rx="{_n(min(radius, w / 2, h / 2))}"'
    )


def _waves(z, u: float) -> str:
    """A few ripples, inside the water also when it is an ellipse."""
    d = ""
    rows = max(1, min(4, int(z.length_cm / (z.width_cm * 0.35 + 1)) + 1))
    for i in range(rows):
        t = (i + 1) / (rows + 1)
        half = z.width_cm * 0.3
        if z.round:
            half *= math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2))
        x = z.x_cm + z.width_cm / 2 - half
        q = half / 2
        d += (
            # no "t" shorthand: the postal's PNG rasterizer does not read it
            f"M{_n(x)} {_n(z.y_cm + z.length_cm * t)}"
            + "".join(f"q{_n(q / 2)} {_n(q * 0.35 * k)} {_n(q)} 0" for k in (-1, 1, -1, 1))
        )
    return (
        f'<path d="{d}" fill="none" stroke="var(--water-2)" stroke-width="{_n(u * 0.9)}"'
        ' stroke-linecap="round"/>'
    )


def _joints(z, step: float, u: float) -> str:
    """Slab joints; an oval patio goes without them."""
    if z.round:
        return ""
    step = max(step, z.width_cm / 12, z.length_cm / 12)
    d = ""
    x = step
    while x < z.width_cm - step * 0.2:
        d += f"M{_n(z.x_cm + x)} {_n(z.y_cm)}v{_n(z.length_cm)}"
        x += step
    y = step
    while y < z.length_cm - step * 0.2:
        d += f"M{_n(z.x_cm)} {_n(z.y_cm + y)}h{_n(z.width_cm)}"
        y += step
    return f'<path d="{d}" stroke="var(--paving-2)" stroke-width="{_n(u * 0.6)}"/>' if d else ""


def _stones(z, u: float) -> str:
    """A path is a run of stepping stones along its long side."""
    tall = z.length_cm >= z.width_cm
    long, wide = (z.length_cm, z.width_cm) if tall else (z.width_cm, z.length_cm)
    n = max(1, min(14, round(long / max(wide * 0.8, 1))))
    s = ""
    for i in range(n):
        mid = (i + 0.5) / n * long
        a, b = wide * 0.42, long / n * 0.4
        cx, cy = (z.x_cm + wide / 2, z.y_cm + mid) if tall else (z.x_cm + mid, z.y_cm + wide / 2)
        rx, ry = (a, b) if tall else (b, a)
        s += (
            f'<rect x="{_n(cx - rx)}" y="{_n(cy - ry)}" width="{_n(2 * rx)}"'
            f' height="{_n(2 * ry)}" rx="{_n(min(rx, ry) * 0.5)}" fill="var(--paving)"'
            f' stroke="var(--paving-2)" stroke-width="{_n(u * 0.5)}"/>'
        )
    return s


def _zone(z, u: float) -> str:
    if z.kind == "pool":
        # the coping, then the water
        return (
            f'{_box(z, 0, 3 * u)} fill="var(--paving)"/>'
            f'{_box(z, 2 * u, 2 * u)} fill="var(--water)"/>' + _waves(z, u)
        )
    if z.kind == "deck":
        return (
            f'{_box(z, 0, u)} fill="var(--paving)" stroke="var(--paving-2)"'
            f' stroke-width="{_n(u * 0.7)}"/>' + _joints(z, 50, u)
        )
    if z.kind == "path":
        return _stones(z, u)
    if z.kind == "build":
        # a hipped roof: the ridge and its four slopes
        x, y, w, h = z.x_cm, z.y_cm, z.width_cm, z.length_cm
        k = min(w, h) / 2
        ax, ay = x + k, y + k
        bx, by = x + w - k, y + h - k
        d = (
            f"M{_n(x)} {_n(y)}L{_n(ax)} {_n(ay)}M{_n(x + w)} {_n(y + h)}L{_n(bx)} {_n(by)}"
            f"M{_n(ax)} {_n(ay)}L{_n(bx)} {_n(by)}"
        )
        d += f"M{_n(x)} {_n(y + h)}L{_n(ax)} {_n(by)}M{_n(x + w)} {_n(y)}L{_n(bx)} {_n(ay)}"
        return (
            f'{_box(z, 0, u)} fill="var(--roof)" stroke="var(--roof-2)" stroke-width="{_n(u)}"/>'
            f'<path d="{d}" fill="none" stroke="var(--roof-2)" stroke-width="{_n(u * 0.8)}"/>'
        )
    if z.kind == "bed":
        return (
            f'{_box(z, u, 3 * u)} fill="var(--dirt)" fill-opacity=".45"'
            f' stroke="var(--bed-edge)" stroke-width="{_n(u)}"/>'
        )
    return ""


def _cut_off(z, cuts) -> bool:
    x, y = z.x_cm + z.width_cm / 2, z.y_cm + z.length_cm / 2
    return any(
        c.x_cm <= x <= c.x_cm + c.width_cm and c.y_cm <= y <= c.y_cm + c.length_cm for c in cuts
    )


def ground_svg(space, u: float, *, grid: str = "") -> str:
    """Everything under the plants. `u` is one drawing unit in cm (about a
    screen pixel and a half); `grid` is markup laid over the bare ground."""
    zones = list(space.zones.all())
    d = _soft_path(outline_loops(space, zones), 5 * u)
    if not d:  # everything cut out: keep something to look at
        return ""
    s = f'<path d="{d}" fill-rule="evenodd" fill="var(--bed)"/>'
    s += grid
    # what a cut-out covers is no longer in the plot, so it is not drawn
    cuts = [z for z in zones if z.kind == "out"]
    s += "".join(_zone(z, u) for z in zones if z.kind != "out" and not _cut_off(z, cuts))
    return s + f'<path d="{d}" fill="none" stroke="var(--bed-edge)" stroke-width="{_n(u)}"/>'
