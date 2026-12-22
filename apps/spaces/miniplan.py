"""A tiny theme-aware top view of a space for the Jardín/Cosecha cards.

Same grammar as apps.share.render's plan (bed, pots, plant footprints)
but without rulers, labels or the north marker — at ~60 px those would
be noise. Colors come from the tokens' CSS vars so it follows day/night.
"""

from xml.sax.saxutils import escape as xml_attr

from django.utils.safestring import mark_safe


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def mini_plan_svg(space, placements) -> str:
    """Inline <svg> preview: the bed + each placement's footprint."""
    W, L = space.width_cm, space.length_cm
    pad = max(W, L) * 0.06
    s = (
        f'<svg viewBox="{_n(-pad)} {_n(-pad)} {_n(W + 2 * pad)} {_n(L + 2 * pad)}"'
        ' aria-hidden="true" focusable="false">'
        f'<rect width="{_n(W)}" height="{_n(L)}" rx="{_n(max(W, L) * 0.05)}"'
        f' fill="var(--bed)" stroke="var(--bed-edge)" stroke-width="{_n(max(W, L) * 0.012)}"/>'
    )
    for pl in sorted(placements, key=lambda p: p.sx * p.sy, reverse=True):
        c = xml_attr(pl.plant.color)
        if pl.potted:
            s += (
                f'<circle cx="{_n(pl.x_cm)}" cy="{_n(pl.y_cm)}"'
                f' r="{_n(pl.pot_diameter_cm / 2)}"'
                f' fill="var(--pot-soil)" stroke="var(--pot)"'
                f' stroke-width="{_n(max(W, L) * 0.014)}"/>'
            )
        s += (
            f'<rect x="{_n(pl.x_cm - pl.sx / 2)}" y="{_n(pl.y_cm - pl.sy / 2)}"'
            f' width="{_n(pl.sx)}" height="{_n(pl.sy)}" rx="{_n(min(pl.sx, pl.sy) * 0.14)}"'
            f' fill="{c}" fill-opacity="var(--plant-fill)"'
            f' stroke="{c}" stroke-width="{_n(max(W, L) * 0.01)}"/>'
        )
    return mark_safe(s + "</svg>")  # noqa: S308 — numbers + escaped colors only
