"""Composite SVGs: the growth strip and the root cross-section.

growth_strip_svg — all four stages in a row with Spanish labels, meant
to sit beside a plant sheet showing how flower and harvest evolve.

root_svg — side view of the root system below a soil line, for the
future soil cross-section view. Root type (taproot / fibrous / rhizome /
bulb / tuberous) is drawn from the descriptor and scaled by its
root_depth / root_spread centimeters.
"""

from functools import cache

from saphi_art.descriptors import STAGES, get_species
from saphi_art.parts import N
from saphi_art.render import (
    H,
    W,
    _check_stage,
    _ground,
    _plant_body,
    _stage_label,
    _wind_style,
)

ROOT_W, ROOT_H, ROOT_SOIL_Y = 120, 96, 16


@cache
def growth_strip_svg(species_key: str, size: int = 520, current: str | None = None) -> str:
    """All four stages in a row with Spanish labels, for the plant sheet.

    ``current`` marks the stage the plant is in now (a rounded highlight plus
    a bolder label), e.g. from the planted_at growth heuristic.
    """
    sp = get_species(species_key)
    k, style = _wind_style(species_key)
    cell, gap = W, 10
    tw = cell * len(STAGES) + gap * (len(STAGES) - 1)
    th = H + 20
    cells = []
    for i, stage in enumerate(STAGES):
        x = i * (cell + gap)
        on = stage == current
        cells.append(f'<g class="strip-cell sc{i}" style="animation-delay:{i * 90}ms">')
        if on:
            cells.append(
                f'<rect class="strip-on" x="{x - 4}" y="-4" width="{cell + 8}" '
                f'height="{th - 4}" rx="14" fill="var(--good-bg)" '
                f'stroke="var(--leaf)" stroke-width="1.5"/>'
                f'<path class="strip-here" d="M{x + cell // 2 - 5} -15h10l-5 8z" '
                f'fill="var(--leaf)"/>'
            )
        cells.append(
            f'<svg x="{x}" y="0" width="{cell}" height="{H}" viewBox="0 0 {W} {H}">'
            f"{_ground()}{_plant_body(sp, stage, k)}</svg>"
            f'<text x="{x + cell // 2}" y="{H + 14}" text-anchor="middle" '
            f'style="font:{"600 " if on else ""}12px var(--f-body)" '
            f'fill="var(--{"leaf" if on else "ink-2"})">'
            f"{_stage_label(sp, stage)}</text></g>"
        )
    # 16px headroom above the strip for the "you are here" marker
    h = round(size * (th + 16) / tw)
    label = f"{sp.name} — etapas de crecimiento"
    # the four stages share one wind style but sway off-beat (sc{i} delay)
    desync = "".join(
        f".sc{i} .w{k}{{animation-delay:{-0.6 - i * 0.55:.2f}s}}" for i in range(len(STAGES))
    )
    strip_css = (
        ".strip-cell{animation:cellIn .4s ease-out backwards}"
        ".strip-on{transform-box:fill-box;transform-origin:center;"
        "animation:stripOn .5s ease-out .3s backwards}"
        ".strip-here{transform-box:fill-box;transform-origin:center;"
        "animation:hereIn .45s ease-out .55s backwards,"
        "hereBob 2.6s ease-in-out 1.2s infinite alternate}"
        "@keyframes cellIn{from{opacity:0;transform:translateY(8px)}}"
        "@keyframes stripOn{from{opacity:0;transform:scale(.6)}}"
        "@keyframes hereIn{from{opacity:0;transform:translateY(-7px)}}"
        "@keyframes hereBob{from{transform:translateY(0)}to{transform:translateY(1.5px)}}"
        f"{desync}"
        "@media (prefers-reduced-motion:reduce)"
        "{.strip-cell,.strip-on,.strip-here{animation:none}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -16 {tw} {th + 16}" '
        f'width="{size}" height="{h}" role="img" aria-label="{label}">'
        f"<title>{label}</title>{style}<style>{strip_css}</style>"
        f"{''.join(cells)}</svg>"
    )


# --- Root systems -----------------------------------------------------------


def _root_frag(paths, color: str, w: float = 1.4) -> str:
    d = "".join(paths)
    return f'<path d="{d}" stroke="{color}" fill="none" stroke-width="{w}" stroke-linecap="round"/>'


def _taproot(sp, cx, y0, depth, spread):
    fills = [
        f'<path d="M{cx - 2} {y0}Q{cx - 3} {N(y0 + depth * 0.5)} {cx} {N(y0 + depth)}'
        f'Q{cx + 3} {N(y0 + depth * 0.5)} {cx + 2} {y0}Z" fill="{sp.root_color}"/>'
    ]
    strokes = []
    for i, side in enumerate((-1, 1, -1, 1)):
        y = y0 + depth * (0.35 + 0.16 * i)
        strokes.append(
            f"M{cx} {N(y)}q{side * spread * 0.4:.0f} {depth * 0.12:.0f} "
            f"{side * spread * 0.55:.0f} {depth * 0.3:.0f}"
        )
    return strokes, fills


def _fibrous(sp, cx, y0, depth, spread):
    strokes = []
    for i in range(9):
        t = i / 8 - 0.5
        x1 = cx + t * spread
        y1 = y0 + depth * (0.55 + 0.45 * (1 - abs(t) * 1.4 if abs(t) < 0.5 else 0.2))
        strokes.append(
            f"M{cx} {y0}Q{cx + t * spread * 0.5:.0f} {N(y0 + depth * 0.4)} {N(x1)} {N(y1)}"
        )
    return strokes, []


def _rhizome(sp, cx, y0, depth, spread):
    y = y0 + depth * 0.45
    strokes = [
        f"M{cx} {y0}V{N(y)}",
        f"M{cx} {N(y)}H{N(cx + spread * 0.7)}M{cx} {N(y)}H{N(cx - spread * 0.55)}",
        f"M{N(cx + spread * 0.5)} {N(y)}q2 6 -1 {depth * 0.4:.0f}",
        f"M{N(cx - spread * 0.4)} {N(y)}q-2 6 -1 {depth * 0.4:.0f}",
        f"M{N(cx + spread * 0.3)} {N(y)}V{N(y - 6)}",  # new shoot heading up
    ]
    return strokes, []


def _bulb(sp, cx, y0, depth, spread):
    fills = [
        f'<ellipse cx="{cx}" cy="{N(y0 + depth * 0.4)}" rx="{N(spread * 0.4)}" '
        f'ry="{N(depth * 0.38)}" fill="{sp.root_color}"/>'
    ]
    yb = y0 + depth * 0.75
    strokes = [
        f"M{cx} {N(yb)}q{t * spread:.0f} 4 {t * spread * 1.4:.0f} {depth * 0.28:.0f}"
        for t in (-0.5, -0.2, 0.2, 0.5)
    ]
    return strokes, fills


def _tuberous(sp, cx, y0, depth, spread):
    strokes = [f"M{cx} {y0}V{N(y0 + depth * 0.3)}"]
    fills = []
    for t in (-0.6, -0.2, 0.25, 0.65):
        tx = cx + t * spread * 0.7
        ty = y0 + depth * (0.45 + 0.2 * abs(t))
        strokes.append(f"M{cx} {N(y0 + depth * 0.3)}Q{N(tx)} {N(ty - 6)} {N(tx)} {N(ty)}")
        fills.append(
            f'<ellipse cx="{N(tx)}" cy="{N(ty + 4)}" rx="4" ry="6" fill="{sp.root_color}"/>'
        )
    return strokes, fills


_ROOT_DRAW = {
    "taproot": _taproot,
    "fibrous": _fibrous,
    "rhizome": _rhizome,
    "bulb": _bulb,
    "tuberous": _tuberous,
}


@cache
def root_frag(species_key: str, stage: str, color: str | None = None) -> dict:
    """Root drawing fragment for the soil cross-section ("Ver raíces").

    Returns the inner <g> markup drawn around (cx, soil_y) plus the drawn
    metrics so a host SVG can rescale it to the catalog's centimeters::

        translate(x_cm soil_y_cm) scale(spread_cm/(2*spread_px) depth_cm/depth_px)
        translate(-cx -soil_y)  →  frag["svg"]

    ``spread_px``/``depth_px`` are the drawing's natural half-width and depth
    in px; ``cx``/``soil_y`` locate the stem base inside the fragment.
    ``color`` overrides the species' natural root color (the cross-section
    tints each root with the plant's marker color so they can be told apart).
    """
    sp = get_species(species_key)
    _check_stage(stage)
    cx = ROOT_W // 2
    y0 = ROOT_SOIL_Y
    depth = 8 + 60 * min(sp.root_depth, 160) / 160
    spread = 8 + 34 * min(sp.root_spread, 260) / 260
    strokes, fills = _ROOT_DRAW[sp.root_type](sp, cx, y0, depth, spread)
    scale = {"brote": 0.3, "crecimiento": 0.65}.get(stage, 1.0)
    if color:
        fills = [f.replace(sp.root_color, color) for f in fills]
    svg = (
        f'<g transform="translate({cx} {y0})scale({scale})translate({-cx} {-y0})">'
        f"{''.join(fills)}{_root_frag(strokes, color or sp.root_color)}</g>"
    )
    return {"svg": svg, "cx": cx, "soil_y": y0, "depth_px": depth, "spread_px": spread}


@cache
def root_svg(species_key: str, stage: str, size: int = 96) -> str:
    """Side view of the root system under a soil line (for the soil sheet)."""
    sp = get_species(species_key)
    frag = root_frag(species_key, stage)
    label = f"{sp.name} — raíces ({_stage_label(sp, stage)})"
    h = round(size * ROOT_H / ROOT_W)
    y0, cx = ROOT_SOIL_Y, ROOT_W // 2
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ROOT_W} {ROOT_H}" '
        f'width="{size}" height="{h}" role="img" aria-label="{label}">'
        f"<title>{label}</title>"
        f'<line x1="0" y1="{y0}" x2="{ROOT_W}" y2="{y0}" stroke="var(--soil)" stroke-width="2"/>'
        f'<path d="M{cx - 3} {y0}h6" stroke="var(--forest)" stroke-width="3"/>'
        f'<rect x="0" y="{y0 + 1}" width="{ROOT_W}" height="{ROOT_H - y0 - 1}" '
        f'fill="var(--pot-soil)"/>'
        f"{frag['svg']}</svg>"
    )
