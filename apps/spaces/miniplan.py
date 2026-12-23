"""A small theme-aware top view of a space for the Inicio, Jardín and Cosecha
cards.

Same grammar as the plan itself (the ground with its shape, pots, square
footprints, each plant seen from above) without rulers, labels or the north
marker. Colors come from the tokens' CSS vars so it follows day/night.
"""

from xml.sax.saxutils import escape as xml_attr

from django.utils.safestring import mark_safe

from saphi_art import TOP_D, top_marker_inner_svg
from saphi_art.descriptors import SPECIES

from .ground import ground_svg
from .growth import current_stage


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def mini_plan_svg(space, placements) -> str:
    """Inline <svg> preview: the bed + each placement as the plan draws it."""
    W, L = space.width_cm, space.length_cm
    big = max(W, L)
    pad = big * 0.03
    s = (
        f'<svg viewBox="{_n(-pad)} {_n(-pad)} {_n(W + 2 * pad)} {_n(L + 2 * pad)}"'
        ' aria-hidden="true" focusable="false">'
    ) + ground_svg(space, big * 0.006)
    # one drawing per species and stage; twins point at the first
    drawn: dict[tuple[str, str], str] = {}
    for pl in sorted(placements, key=lambda p: p.sx * p.sy, reverse=True):
        c = xml_attr(pl.plant.color)
        # a low plant on the lawn stands in its own patch of worked soil
        patch = space.kind == "garden" and pl.h < 250
        fill, alpha = ("var(--dirt)", ".82") if patch else (c, "var(--plant-fill)")
        if pl.potted:
            s += (
                f'<circle cx="{_n(pl.x_cm)}" cy="{_n(pl.y_cm)}"'
                f' r="{_n(pl.pot_diameter_cm / 2)}"'
                f' fill="var(--pot-soil)" stroke="var(--pot)"'
                f' stroke-width="{_n(big * 0.014)}"/>'
            )
        s += (
            f'<rect x="{_n(pl.x_cm - pl.sx / 2)}" y="{_n(pl.y_cm - pl.sy / 2)}"'
            f' width="{_n(pl.sx)}" height="{_n(pl.sy)}" rx="{_n(min(pl.sx, pl.sy) * 0.14)}"'
            f' fill="{fill}" fill-opacity="{alpha}"'
            f' stroke="{c}" stroke-width="{_n(big * 0.006)}"/>'
        )
        key = pl.plant.art_key
        if key not in SPECIES:
            continue
        side = min(pl.sx, pl.sy) * 0.9
        box = (
            f'x="{_n(pl.x_cm - side / 2)}" y="{_n(pl.y_cm - side / 2)}"'
            f' width="{_n(side)}" height="{_n(side)}"'
        )
        look = (key, current_stage(pl))
        if look not in drawn:
            drawn[look] = f"mp{space.pk}-{len(drawn)}"
            s += (
                f'<symbol id="{drawn[look]}" viewBox="0 0 {TOP_D} {TOP_D}">'
                f"{top_marker_inner_svg(*look)}</symbol>"
            )
        s += f'<use href="#{drawn[look]}" {box}/>'
    return mark_safe(s + "</svg>")  # noqa: S308 — numbers + escaped colors + own art
