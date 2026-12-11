"""Composite scenes: multi-plant illustrations for the public landing.

patio_scene_svg — the landing hero: a small patio with five species
swaying in the wind on a shared soil line, and a faint glimpse of their
roots below it (a teaser for the "Ver raíces" soil view inside the app).

scale_grid_svg — the "Tu espacio a escala" benefit figure: a measured
bed grid with two plant footprints drawn at adult spread.

sow_strip_svg — the "Qué sembrar cada mes" benefit figure: a tiny
brote -> cosecha progression of one species.

Every drawing reuses the descriptor-driven bodies (render/sheets), so
species look identical to the catalog and all structure colors come from
the app's CSS custom properties (light/dark just work, motion is off
under prefers-reduced-motion via the generated wind styles and the
global app rule).
"""

from functools import cache

from saphi_art.descriptors import get_species
from saphi_art.render import SY, H, W, _plant_body, plant_inner_svg
from saphi_art.sheets import root_frag

SCENE_W, SCENE_H, SOIL_Y = 360, 190, 140

# (species key, stage, cell-left x, scale) in paint order: back row first,
# low front plants last so they overlap naturally.
_PLANTS = (
    ("salvia-rosmarinus", "flor", -16, 0.85),
    ("lavandula-angustifolia", "flor", 206, 0.8),
    ("solanum-lycopersicum", "fruto", 84, 0.95),
    ("daucus-carota", "fruto", 292, 0.6),
    ("lactuca-sativa", "fruto", 168, 0.55),
)

_SCENE_STYLE = (
    "<style>"
    ".m1,.m2,.m3{animation:mote 8s ease-in-out infinite alternate}"
    ".m2{animation-duration:11s;animation-delay:-3s}"
    ".m3{animation-duration:9.5s;animation-delay:-6s}"
    "@keyframes mote{from{transform:translate(0,0)}to{transform:translate(-14px,-7px)}}"
    "@media (prefers-reduced-motion:reduce){.m1,.m2,.m3{animation:none}}"
    "</style>"
)


def _plant_cell(key, stage, x, s):
    return (
        f'<svg x="{x}" y="{round(SOIL_Y - SY * s)}" width="{round(W * s)}" '
        f'height="{round(H * s)}" viewBox="0 0 {W} {H}" style="overflow:visible">'
        f"{plant_inner_svg(key, stage)}</svg>"
    )


def _root_glimpse(key, stage, x, s):
    frag = root_frag(key, stage)
    rs = min(0.62, 40 / frag["depth_px"])  # deepest roots still fit the band
    stem_x = x + (W // 2) * s
    return (
        f'<g transform="translate({stem_x:.0f} {SOIL_Y + 1})'
        f'scale({rs:.2f})translate(-{frag["cx"]} -{frag["soil_y"]})">'
        f"{frag['svg']}</g>"
    )


@cache
def patio_scene_svg(size: int = 348) -> str:
    """A patio bed seen from the side: plants above, roots faintly below."""
    sun = (
        '<circle cx="326" cy="30" r="26" fill="var(--warn)" opacity=".08"/>'
        '<circle cx="326" cy="30" r="15" fill="var(--warn)" opacity=".22"/>'
    )
    motes = (
        '<circle class="m1" cx="70" cy="52" r="1.7" fill="var(--ink-3)" opacity=".5"/>'
        '<circle class="m2" cx="180" cy="28" r="1.4" fill="var(--ink-3)" opacity=".4"/>'
        '<circle class="m3" cx="268" cy="62" r="1.9" fill="var(--ink-3)" opacity=".45"/>'
    )
    soil = (
        f'<rect x="0" y="{SOIL_Y + 1}" width="{SCENE_W}" '
        f'height="{SCENE_H - SOIL_Y - 1}" fill="var(--pot-soil)"/>'
        f'<g class="scene-roots" opacity=".38">'
        f"{''.join(_root_glimpse(*p) for p in _PLANTS)}</g>"
        f'<line class="scene-soil" x1="0" y1="{SOIL_Y}" x2="{SCENE_W}" '
        f'y2="{SOIL_Y}" stroke="var(--soil)" stroke-width="2"/>'
        + "".join(
            f'<path d="M{gx} {SOIL_Y}q1.5 -7 3 -9M{gx + 4.5} {SOIL_Y}q1.5 -5 2.5 -7" '
            f'stroke="var(--leaf)" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
            for gx in (30, 100, 180, 240, 306, 348)
        )
    )
    names = [get_species(key).name.lower() for key, *_ in _PLANTS]
    label = (
        f"Un patio con {', '.join(names[:-1])} y {names[-1]}; debajo de la tierra se ven las raíces"
    )
    h = round(size * SCENE_H / SCENE_W)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SCENE_W} {SCENE_H}" '
        f'width="{size}" height="{h}" role="img" aria-label="{label}" class="patio-art">'
        f"<title>{label}</title>{_SCENE_STYLE}{sun}{motes}{soil}"
        # plants paint over the soil band: clip anything drawn below their base
        f'<clipPath id="patio-above"><rect x="-40" y="-60" width="{SCENE_W + 80}" '
        f'height="{SOIL_Y + 60 + 1}"/></clipPath>'
        f'<g clip-path="url(#patio-above)">'
        f"{''.join(_plant_cell(*p) for p in _PLANTS)}</g></svg>"
    )


@cache
def scale_grid_svg(size: int = 44) -> str:
    """A measured bed grid with two plant footprints at adult spread."""
    w, h = 44, 40
    lines = "".join(
        f'<line x1="{x}" y1="2" x2="{x}" y2="{h - 2}" stroke="var(--bed-line)" stroke-width="1"/>'
        for x in (8, 16, 24, 32)
    ) + "".join(
        f'<line x1="2" y1="{y}" x2="{w - 2}" y2="{y}" stroke="var(--bed-line)" stroke-width="1"/>'
        for y in (8, 16, 24, 32)
    )
    grid = (
        f'<g class="grid">{lines}<rect x="2" y="2" width="{w - 4}" height="{h - 4}" '
        f'fill="none" stroke="var(--bed-major)" stroke-width="1.4" rx="4"/></g>'
    )
    footprints = (
        '<circle class="fp" cx="16" cy="21" r="9" fill="var(--good-bg)" '
        'stroke="var(--leaf)" stroke-width="1.4" stroke-dasharray="3 2.6"/>'
        '<circle cx="16" cy="21" r="2.6" fill="var(--leaf)"/>'
        '<circle class="fp fp2" cx="32" cy="15" r="6" fill="var(--pot-soil)" '
        'stroke="var(--soil)" stroke-width="1.4" stroke-dasharray="3 2.4"/>'
        '<circle cx="32" cy="15" r="2.2" fill="var(--soil)"/>'
    )
    style = (
        "<style>.fp{transform-box:fill-box;transform-origin:center;"
        "animation:fp 3.8s ease-in-out infinite alternate}"
        ".fp2{animation-delay:-1.9s}"
        "@keyframes fp{from{transform:scale(1)}to{transform:scale(1.07)}}"
        "@media (prefers-reduced-motion:reduce){.fp{animation:none}}</style>"
    )
    label = "Una cuadrícula a escala con dos huellas de plantas"
    hh = round(size * h / w)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{size}" height="{hh}" role="img" aria-label="{label}" class="scale-grid">'
        f"<title>{label}</title>{style}{grid}{footprints}</svg>"
    )


@cache
def sow_strip_svg(size: int = 58, species_key: str = "solanum-lycopersicum") -> str:
    """Three stages of one species in a row: brote -> crecimiento -> cosecha."""
    sp = get_species(species_key)
    w, h, soil = 58, 44, 38
    cw = 18
    cells = "".join(
        f'<g class="sow-cell" data-stage="{stage}">'
        f'<svg x="{2 + i * 20}" y="{round(soil - SY * cw / W, 1)}" width="{cw}" '
        f'height="{round(H * cw / W, 1)}" viewBox="0 0 {W} {H}" style="overflow:visible">'
        f"{_plant_body(sp, stage, 0)}</svg></g>"
        for i, stage in enumerate(("brote", "crecimiento", "fruto"))
    )
    label = f"{sp.name}: de brote a cosecha"
    hh = round(size * h / w)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{size}" height="{hh}" role="img" aria-label="{label}" class="sow-strip">'
        f"<title>{label}</title>"
        f'<line class="sow-soil" x1="2" y1="{soil}" x2="{w - 2}" y2="{soil}" '
        f'stroke="var(--soil)" stroke-width="1.4"/>{cells}</svg>'
    )
