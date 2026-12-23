"""Server-side SVG of the to-scale plan (top view), for the public share
page and the downloadable postal.

A read-only port of the prototype's ``sandboxSVG``: same padding, rulers,
north marker, footprints, pots, species art markers and label rows — minus
the interactive layers (selection, issue flags, drag). Colors come from a
palette dict: the page palette keeps CSS variables so light/dark themes
just work; the postal palette uses literal colors so the downloaded file
is self-contained and rasterizable to PNG.
"""

import math

from apps.share.xmlsafe import attr as xml_attr
from apps.share.xmlsafe import text as xml_text
from apps.spaces.ground import ground_svg, pot_svg
from apps.spaces.growth import current_stage, size_now
from apps.spaces.models import Space
from apps.spaces.rows import plant_row
from saphi_art.descriptors import SPECIES
from saphi_art.icon import PRODUCE_MAX, plant_icon, produce_keys

# Public page: the same variables the sandbox uses, resolved by the theme.
PAGE_PALETTE = {
    "bed": "var(--bed)",
    "bed_edge": "var(--bed-edge)",
    "bed_line": "var(--bed-line)",
    "bed_major": "var(--bed-major)",
    "ink": "var(--ink)",
    "ink2": "var(--ink-2)",
    "ink3": "var(--ink-3)",
    "paper": "var(--paper)",
    "pot": "var(--pot)",
    "pot_soil": "var(--pot-soil)",
    "soil": "var(--soil)",
    "glass": "var(--glass-strong)",
    "forest": "var(--forest)",
    "forest_ink": "var(--forest-ink)",
    "warn": "var(--warn)",
    "good": "var(--good)",
    "plant_fill": "var(--plant-fill)",
    "f_body": "var(--f-body)",
    "f_mono": "var(--f-mono)",
    "f_display": "var(--f-display)",
}

# Postal: literal light-theme hexes — the file must render identically in
# WhatsApp, the gallery and the PNG rasterizer (no CSS variables outside).
POSTAL_PALETTE = {
    "bed": "#F1E9DE",
    "bed_edge": "rgba(123,82,54,.28)",
    "bed_line": "rgba(123,82,54,.10)",
    "bed_major": "rgba(123,82,54,.26)",
    "ink": "#1B2620",
    "ink2": "#4F5E54",
    "ink3": "#65726A",
    "paper": "#F8FAF6",
    "pot": "#B4643E",
    "pot_soil": "rgba(92,62,44,.30)",
    "soil": "#7B5236",
    "glass": "rgba(255,255,255,.84)",
    "forest": "#1F4A34",
    "forest_ink": "#F4F8F3",
    "warn": "#9A600E",
    "good": "#2F7A45",
    "plant_fill": ".24",
    "f_body": "Figtree, 'Segoe UI', system-ui, sans-serif",
    "f_mono": "'IBM Plex Mono', ui-monospace, Consolas, monospace",
    "f_display": "'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif",
}


def _n(v: float) -> str:
    """Compact number for SVG attributes (trailing zeros trimmed)."""
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _fmt_m(cm: float) -> str:
    """Prototype's fmtM: meters with comma decimal, no trailing zeros."""
    return f"{cm / 100:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def plan_markup(space: Space, placements, palette: dict, scale: float, *, max_labels=None) -> str:
    """Inner SVG markup of the top view at `scale` px-per-cm.

    `placements` are Placement rows with `plant` already fetched. The
    returned markup assumes a ``viewBox="-pad.l -pad.t vbW vbH"`` set by
    the caller — see ``plan_viewbox`` for the exact values.
    """
    pad_l, pad_r = 26 / scale, 4 / scale
    W, L = space.width_cm, space.length_cm
    px = 1 / scale
    P = palette
    s = ""
    cut = any(z.kind == "out" for z in space.zones.all())
    # grid: explicit lines (not <pattern>) so the PNG rasterizer stays simple
    # over the ground only: the corners cut off the plot stay bare
    grid = ""
    if space.cell_size_cm * scale >= 5 and not cut:
        step = space.cell_size_cm
        for gx in range(step, W, step):
            grid += (
                f'<line x1="{_n(gx)}" y1="0" x2="{_n(gx)}" y2="{_n(L)}" '
                f'stroke="{P["bed_line"]}" stroke-width="{_n(px)}"/>'
            )
        for gy in range(step, L, step):
            grid += (
                f'<line x1="0" y1="{_n(gy)}" x2="{_n(W)}" y2="{_n(gy)}" '
                f'stroke="{P["bed_line"]}" stroke-width="{_n(px)}"/>'
            )
    for gx in () if cut else range(100, W, 100):
        grid += (
            f'<line x1="{_n(gx)}" y1="0" x2="{_n(gx)}" y2="{_n(L)}" '
            f'stroke="{P["bed_major"]}" stroke-width="{_n(px)}"/>'
        )
    for gy in () if cut else range(100, L, 100):
        grid += (
            f'<line x1="0" y1="{_n(gy)}" x2="{_n(W)}" y2="{_n(gy)}" '
            f'stroke="{P["bed_major"]}" stroke-width="{_n(px)}"/>'
        )
    # the shared drawings paint with the page's variables; the postal has its own
    own = (("var(--bed)", "bed"), ("var(--bed-edge)", "bed_edge"))
    own += (("var(--pot)", "pot"), ("var(--pot-soil)", "pot_soil"))

    def paint(markup: str) -> str:
        for var, name in own:
            markup = markup.replace(var, P[name])
        return markup

    s += paint(ground_svg(space, 1.5 * px, grid=grid))

    # rulers (mono): x labels on top, y labels on the left gutter
    fs = 10 * px
    step_m = max(100, math.ceil(W / 3 / 100) * 100) if W * scale < 200 else 100
    for x in range(0, W + 1, step_m):
        anchor = "start" if x == 0 else "middle"
        suffix = "" if x == 0 else " m"
        s += (
            f'<text class="ruler" x="{_n(x)}" y="{_n(-8 * px)}" font-size="{_n(fs)}" '
            f'font-family="{P["f_mono"]}" fill="{P["ink3"]}" text-anchor="{anchor}">'
            f"{x // 100}{suffix}</text>"
        )
    step_y = max(100, math.ceil(L / 3 / 100) * 100) if L * scale < 200 else 100
    for y in range(step_y, L + 1, step_y):
        s += (
            f'<text class="ruler" x="{_n(-6 * px)}" y="{_n(y + 3.5 * px)}" font-size="{_n(fs)}" '
            f'font-family="{P["f_mono"]}" fill="{P["ink3"]}" text-anchor="end">{y // 100}</text>'
        )

    # north marker (rotated by the space's orientation)
    rot = -(space.orientation_deg or 0)
    s += (
        f'<g transform="translate({_n(W - 14 * px)} {_n(14 * px)}) rotate({_n(rot)})" opacity=".8">'
        f'<circle r="{_n(9 * px)}" fill="{P["glass"]}" stroke="{P["bed_edge"]}" '
        f'stroke-width="{_n(px)}"/>'
        f'<path d="M0 {_n(-5 * px)} L{_n(3.2 * px)} {_n(3 * px)} L0 {_n(1.5 * px)} '
        f'L{_n(-3.2 * px)} {_n(3 * px)}Z" fill="{P["soil"]}"/></g>'
    )
    s += (
        f'<text class="ruler" x="{_n(W - 14 * px)}" y="{_n(34 * px)}" font-size="{_n(fs)}" '
        f'font-family="{P["f_mono"]}" fill="{P["ink3"]}" text-anchor="middle">N</text>'
    )

    # plants: larger footprints first so small ones stay on top
    order = sorted(placements, key=lambda p: p.sx * p.sy, reverse=True)
    labels = []
    for pl in order:
        c = pl.plant
        s += f'<g transform="translate({_n(pl.x_cm)} {_n(pl.y_cm)})">'
        # the size it has today, as on the plan itself
        k = size_now(pl) or 1
        sx, sy = pl.sx * k, pl.sy * k
        if pl.potted:
            rim = min(max(min(sx, sy) * 0.08, 2.5 * px), 5 * px)
            s += paint(pot_svg(pl, sx, sy, rim))
        else:
            s += (
                f'<rect x="{_n(-sx / 2)}" y="{_n(-sy / 2)}" width="{_n(sx)}" '
                f'height="{_n(sy)}" rx="{_n(min(sx, sy) * 0.14)}" fill="{c.color}" '
                f'fill-opacity="{P["plant_fill"]}" stroke="{c.color}" '
                f'stroke-width="{_n(1.5 * px)}"/>'
            )
        # species illustration as the marker; initial letter when too small
        cell, spots = plant_row(sx, sy, 1 if pl.potted else pl.how_many, 11 * px)
        mw = cell * 0.84
        if c.art_key in produce_keys():
            mw = min(mw, max(W, L) * PRODUCE_MAX)
        if (len(spots) > 1 or mw * scale >= 15) and c.art_key in SPECIES:
            view, art = plant_icon(c.art_key, current_stage(pl), flat=P is POSTAL_PALETTE)
            for dx, dy in spots:
                s += (
                    f'<svg x="{_n(dx - mw / 2)}" y="{_n(dy - mw / 2)}" width="{_n(mw)}" '
                    f'height="{_n(mw)}" viewBox="{view}">{art}</svg>'
                )
        else:
            r = max(4.5 * px, min(sx, sy) * 0.12)
            count = pl.how_many
            s += f'<circle r="{_n(r)}" fill="{c.color}"/>'
            s += (
                f'<text y="{_n(2.6 * px)}" font-size="{_n(8 * px)}" font-family="{P["f_body"]}" '
                f'font-weight="700" fill="{P["paper"]}" text-anchor="middle">'
                f"{xml_text(c.name[0])}{count if count and count > 1 else ''}</text>"
            )
        s += "</g>"
        wpx = min(pl.sx, pl.sy) * scale
        label = c.name.split(" ")[0] if len(c.name) > 11 and wpx < 80 else c.name
        count = pl.how_many
        labels.append({"pl": pl, "label": label, "count": count, "inside": wpx >= 30})

    if max_labels is not None:
        labels = labels[:max_labels]  # `order` is already largest-first

    # name labels: inside the footprint when it fits, else above in
    # staggered rows with collision avoidance (prototype rules)
    lfs = 10.5 * px
    s += f'<g font-size="{_n(lfs)}">'
    row_end = [None, None, None, None]
    for lbl in sorted(labels, key=lambda lbl: lbl["pl"].x_cm):
        pl = lbl["pl"]
        label = xml_text(lbl["label"])
        count = f" ×{lbl['count']}" if lbl["count"] and lbl["count"] > 1 else ""
        lbl_attrs = (
            f'font-family="{P["f_body"]}" font-weight="600" fill="{P["ink"]}" '
            f'stroke="{P["bed"]}" stroke-width="{_n(3 * px)}" paint-order="stroke" '
            f'stroke-linejoin="round" text-anchor="middle"'
        )
        if lbl["inside"]:
            ly = pl.y_cm + min(pl.sy / 2 - 5 * px, pl.sy * 0.42)
            s += (
                f'<text class="pl-lbl" x="{_n(pl.x_cm)}" y="{_n(ly)}" '
                f"{lbl_attrs}>{label}{count}</text>"
            )
            continue
        lw = (len(lbl["label"]) * 5.9 + 10 + (14 if lbl["count"] and lbl["count"] > 1 else 0)) * px
        cx0 = min(max(pl.x_cm, -pad_l + lw / 2 + px), W + pad_r - lw / 2 - px)
        row = 0
        while (
            row < len(row_end)
            and row_end[row] is not None
            and cx0 - lw / 2 - 3 * px <= row_end[row]
        ):
            row += 1
        if row >= len(row_end):
            emptiest = lambda r: row_end[r] if row_end[r] is not None else -1e9  # noqa: E731
            row = min(range(len(row_end)), key=emptiest)
        row_end[row] = cx0 + lw / 2
        ly = pl.y_cm - pl.sy / 2 - (7 + row * 13) * px
        s += f'<text class="pl-lbl" x="{_n(cx0)}" y="{_n(ly)}" {lbl_attrs}>{label}{count}</text>'
        if row > 0 or abs(cx0 - pl.x_cm) > 2 * px:
            s += (
                f'<line x1="{_n(cx0)}" y1="{_n(ly + 3 * px)}" x2="{_n(pl.x_cm)}" '
                f'y2="{_n(pl.y_cm - pl.sy / 2 - px)}" stroke="{P["ink3"]}" '
                f'stroke-width="{_n(0.7 * px)}" stroke-dasharray="2 2" opacity=".7"/>'
            )
    s += "</g>"
    return s


def plan_viewbox(space: Space, scale: float) -> tuple[float, float, float, float]:
    """(x, y, w, h) of the plan viewBox at `scale` px-per-cm."""
    pad_l, pad_t, pad_r, pad_b = 26 / scale, 22 / scale, 4 / scale, 4 / scale
    return -pad_l, -pad_t, space.width_cm + pad_l + pad_r, space.length_cm + pad_t + pad_b


def plan_svg(
    space: Space,
    placements,
    *,
    palette: dict = PAGE_PALETTE,
    width_px: float = 348,
    max_labels=None,
) -> str:
    """Complete responsive <svg> of the plan for the public page."""
    scale = width_px / space.width_cm
    vbx, vby, vbw, vbh = plan_viewbox(space, scale)
    n_plants = len(placements)
    aria = (
        f"{space.name}, {_fmt_m(space.width_cm)} por {_fmt_m(space.length_cm)} "
        f"metros, {n_plants} plantas"
    )
    inner = plan_markup(space, placements, palette, scale, max_labels=max_labels)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{_n(vbx)} {_n(vby)} {_n(vbw)} {_n(vbh)}" '
        f'role="group" aria-label="{xml_attr(aria)}" '
        f'style="width:100%;height:auto;display:block">{inner}</svg>'
    )
