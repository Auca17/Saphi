"""A small theme-aware top view of a space for the Inicio, Jardín and Cosecha
cards.

Same grammar as the plan itself (the ground with its shape, pots, square
footprints, each plant with its icon) without rulers, labels or the north
marker. Colors come from the tokens' CSS vars so it follows day/night.
"""

from xml.sax.saxutils import escape as xml_attr

from django.utils.safestring import mark_safe

from saphi_art.descriptors import SPECIES
from saphi_art.icon import PRODUCE_MAX, plant_icon, produce_keys

from .ground import ground_svg, pot_svg
from .growth import current_stage, is_ready, size_now
from .rows import plant_row


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


DOTS = 9  # along the longest side
MIN_ART = 0.07  # smallest drawing, as a share of the longest side


def _texture(space, r: float) -> str:
    """Evenly spread dots over the ground. Lines per metre left a narrow plot
    with a single stray one down its side; at this size nobody measures."""
    W, L = space.width_cm, space.length_cm
    cuts = [z for z in space.zones.all() if z.kind == "out"]
    nx, ny = (max(2, round(DOTS * side / max(W, L))) for side in (W, L))
    d = ""
    for i in range(nx):
        for j in range(ny):
            x, y = (i + 0.5) * W / nx, (j + 0.5) * L / ny
            if not any(
                z.x_cm <= x <= z.x_cm + z.width_cm and z.y_cm <= y <= z.y_cm + z.length_cm
                for z in cuts
            ):
                d += f"M{_n(x)} {_n(y)}h0"
    return (
        f'<path d="{d}" stroke="var(--bed-major)" stroke-width="{_n(r)}" stroke-linecap="round"/>'
    )


def mini_plan_svg(space, placements) -> str:
    """Inline <svg> preview: the bed + each placement as the plan draws it."""
    W, L = space.width_cm, space.length_cm
    big = max(W, L)
    pad = big * 0.03
    s = (
        f'<svg viewBox="{_n(-pad)} {_n(-pad)} {_n(W + 2 * pad)} {_n(L + 2 * pad)}"'
        ' aria-hidden="true" focusable="false">'
    ) + ground_svg(space, big * 0.006, grid=_texture(space, big * 0.012))
    # one drawing per species and stage; twins point at the first
    drawn: dict[tuple[str, str], str] = {}
    for pl in sorted(placements, key=lambda p: p.sx * p.sy, reverse=True):
        c = xml_attr(pl.plant.color)
        k = size_now(pl) or 1
        sx, sy = pl.sx * k, pl.sy * k
        if pl.potted:
            s += f'<g transform="translate({_n(pl.x_cm)} {_n(pl.y_cm)})">'
            s += pot_svg(pl, sx, sy, big * 0.014) + "</g>"
        else:
            s += (
                f'<rect x="{_n(pl.x_cm - sx / 2)}" y="{_n(pl.y_cm - sy / 2)}"'
                f' width="{_n(sx)}" height="{_n(sy)}" rx="{_n(min(sx, sy) * 0.14)}"'
                f' fill="{c}" fill-opacity="var(--plant-fill)"'
                f' stroke="{c}" stroke-width="{_n(big * 0.006)}"/>'
            )
        key = pl.plant.art_key
        if key not in SPECIES:
            continue
        # a seedling or a narrow pot still shows which plant it is
        cell, spots = plant_row(sx, sy, 1 if pl.potted else pl.how_many, big * 0.04)
        side = cell * 0.9 if len(spots) > 1 else max(cell * 0.9, big * MIN_ART)
        if key in produce_keys():
            side = min(side, big * PRODUCE_MAX)
        look = (key, current_stage(pl))
        if look not in drawn:
            drawn[look] = f"mp{space.pk}-{len(drawn)}"
            view, art = plant_icon(*look)
            s += f'<symbol id="{drawn[look]}" viewBox="{view}">{art}</symbol>'
        for dx, dy in spots:
            s += (
                f'<use href="#{drawn[look]}" x="{_n(pl.x_cm + dx - side / 2)}"'
                f' y="{_n(pl.y_cm + dy - side / 2)}" width="{_n(side)}" height="{_n(side)}"/>'
            )
        if is_ready(pl):
            s += (
                f'<circle cx="{_n(pl.x_cm - sx / 2)}" cy="{_n(pl.y_cm - sy / 2)}"'
                f' r="{_n(big * 0.02)}" fill="var(--good)" stroke="var(--bed)"'
                f' stroke-width="{_n(big * 0.008)}"/>'
            )
    return mark_safe(s + "</svg>")  # noqa: S308 — numbers + escaped colors + own art
