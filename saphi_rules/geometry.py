"""Geometry and placement helpers — port of the prototype's `rAt`,
`gapBetween`, `freeSoil`, `findFreeSpot`, `snap` and `clamp`.

Distances are centimeters; a footprint is an ellipse (adult spread x/y) around
the placement point. Division follows JS IEEE-754 rules (see `_js.py`) so
degenerate input (identical points, zero-size plants) behaves exactly like
the prototype instead of raising.
"""

import math

from saphi_rules._js import js_div, js_round
from saphi_rules.types import Footprint, FreeSoil, FreeSpot, Space


def snap(v: float, cell: float) -> float:
    """Prototype `snap`: round to the nearest grid multiple."""
    return js_round(v / cell) * cell


def clamp(v: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, v))


def r_at(spread_x_cm: float, spread_y_cm: float, dx: float, dy: float) -> float:
    """Ellipse radius from the center toward direction (dx, dy).

    Port of `rAt(p, dx, dy)`. Degenerate cases behave like JS: coincident
    centers (dx = dy = 0) or a zero-size axis can yield inf/NaN.
    """
    a, b = spread_x_cm / 2, spread_y_cm / 2
    d = math.hypot(dx, dy) or 1.0
    c, s = dx / d, dy / d
    return js_div(a * b, math.sqrt((b * c) ** 2 + (a * s) ** 2))


def gap_between_ax(
    ax: float,
    ay: float,
    asx: float,
    asy: float,
    bx: float,
    by: float,
    bsx: float,
    bsy: float,
) -> float:
    """Raw `gapBetween` on scalars: signed edge-to-edge distance between two
    ellipses measured along the line of centers (negative = overlap)."""
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy)
    return d - r_at(asx, asy, dx, dy) - r_at(bsx, bsy, -dx, -dy)


def gap_between(a: Footprint, b: Footprint) -> float:
    return gap_between_ax(
        a.x_cm,
        a.y_cm,
        a.spread_x_cm,
        a.spread_y_cm,
        b.x_cm,
        b.y_cm,
        b.spread_x_cm,
        b.spread_y_cm,
    )


def free_soil(space: Space) -> FreeSoil:
    """Port of `freeSoil`: sample the space on an adaptive grid and report the
    share of sample points not covered by any plant ellipse."""
    c = max(10, math.ceil(math.sqrt((space.width_cm * space.length_cm) / 20000)))
    # Hoist per-plant geometry out of the sample loop and precompute each
    # ellipse's bounding box: a sample outside the box can never satisfy
    # dx^2 + dy^2 <= 1, so most plants reject on four comparisons instead of
    # two js_div calls. Result is IEEE-identical: a zero or NaN half-spread
    # never covers a sample under js_div (nan or +-inf never compares <= 1),
    # so those placements are skipped outright; for real numbers js_div is
    # just a/b, |hx| squares the same as hx, and an infinite half-spread
    # divides to 0 exactly like js_div.
    ellipses = []
    for p in space.placements:
        hx, hy = abs(p.sx / 2), abs(p.sy / 2)
        if not (hx > 0 and hy > 0):
            continue
        x_cm, y_cm = p.x_cm, p.y_cm
        ellipses.append((x_cm, y_cm, hx, hy, x_cm - hx, x_cm + hx, y_cm - hy, y_cm + hy))
    tot = cov = 0
    y = c / 2
    while y < space.length_cm:
        x = c / 2
        while x < space.width_cm:
            tot += 1
            for px, py, hx, hy, xlo, xhi, ylo, yhi in ellipses:
                if xlo <= x <= xhi and ylo <= y <= yhi:
                    dx = (x - px) / hx
                    dy = (y - py) / hy
                    if dx * dx + dy * dy <= 1:
                        cov += 1
                        break
            x += c
        y += c
    pct = int(js_round((tot - cov) / tot * 100)) if tot else 100
    return FreeSoil(pct=pct, area_m2=(space.width_cm * space.length_cm / 1e4) * (pct / 100))


def find_free_spot(space: Space, spread_x_cm: float, spread_y_cm: float) -> FreeSpot:
    """Port of `findFreeSpot`: first grid point (row-major from the top-left)
    whose footprint does not overlap any existing plant, or the snapped
    center with ok=False."""
    step = space.cell_size_cm
    # Same scan as the prototype; footprints are resolved once so each cell
    # check is scalar math, not a Footprint allocation per placement.
    footprints = [p.footprint for p in space.placements]
    y = spread_y_cm / 2
    while y <= space.length_cm - spread_y_cm / 2:
        x = spread_x_cm / 2
        while x <= space.width_cm - spread_x_cm / 2:
            if all(
                gap_between_ax(
                    x, y, spread_x_cm, spread_y_cm, f.x_cm, f.y_cm, f.spread_x_cm, f.spread_y_cm
                )
                >= 0
                for f in footprints
            ):
                return FreeSpot(snap(x, step), snap(y, step), True)
            x += step
        y += step
    return FreeSpot(
        snap(space.width_cm / 2, step),
        snap(space.length_cm / 2, step),
        False,
    )
