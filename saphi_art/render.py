"""Public SVG API: plant_svg.

Output is deterministic (seeded per species), self-contained (inline
<style>, no external assets), accessible (<title> + role="img"), and
themed through the app's CSS custom properties so light/dark just work.
Wind is CSS-only: a small rotate around the stem base, phased per species
so plants do not sway in sync, and fully disabled under
prefers-reduced-motion.
"""

import json
import zlib
from functools import cache
from pathlib import Path

from saphi_art import archetypes
from saphi_art.descriptors import STAGES, get_species, stage_label
from saphi_art.motion import motion_profile, species_uses_tips

W, H, SY = 120, 150, 136


def _phase(key: str) -> int:
    return zlib.crc32(key.encode())


def _wind_style(key: str) -> tuple[int, str]:
    """(suffix, <style>) — deterministic per-species wind animation.

    The motion comes from the species' archetype profile (saphi_art/motion):
    a body sway, a trailing head/crown layer, a phase-staggered leaf-tip
    layer (flutter for feathery, wave for grasses, a faint ripple for
    rosettes) and an occasional gust. Phases/durations jitter off
    ``crc32(key)`` so plants never sway in sync.
    """
    h = _phase(key)
    k = h % 997
    m = motion_profile(get_species(key))
    dur1 = m.sway_dur + (h % 15) / 10
    durg = m.gust_dur + ((h >> 6) % 61) / 10
    d1 = -(h % 40) / 10
    d2 = d1 - m.head_lag  # heads trail the stem
    dg = -((h >> 12) % 100) / 10  # desync gusts across species
    dt = -(h % 23) / 10  # tip flutter phase
    sp = get_species(key)
    tips = ""
    if m.tip_mode and species_uses_tips(sp):
        tips = (
            f".t{k}a,.t{k}b,.t{k}c{{animation:t{k} {m.tip_dur:.1f}s ease-in-out "
            f"{dt:.1f}s infinite alternate}}"
            f".t{k}b{{animation-delay:{dt - m.tip_dur / 3:.1f}s}}"
            f".t{k}c{{animation-delay:{dt - 2 * m.tip_dur / 3:.1f}s}}"
        )
        prop = "skewX" if m.tip_mode == "wave" else "rotate"
        tips += (
            f"@keyframes t{k}{{from{{transform:{prop}({-m.tip_deg:.1f}deg)}}"
            f"to{{transform:{prop}({m.tip_deg:.1f}deg)}}}}"
        )
    css = (
        f".w{k},.v{k},.g{k},.t{k}a,.t{k}b,.t{k}c"
        f"{{transform-box:fill-box;transform-origin:50% 100%}}"
        f".w{k}{{animation:a{k} {dur1:.1f}s ease-in-out {d1:.1f}s infinite alternate}}"
        f".v{k}{{animation:b{k} {dur1:.1f}s ease-in-out {d2:.1f}s infinite alternate}}"
        f".g{k}{{animation:g{k} {durg:.1f}s ease-in-out {dg:.1f}s infinite}}"
        f"{tips}"
        f"@keyframes a{k}{{from{{transform:rotate({-m.sway_deg:.1f}deg)}}"
        f"to{{transform:rotate({m.sway_deg:.1f}deg)}}}}"
        f"@keyframes b{k}{{from{{transform:rotate({-m.head_deg:.1f}deg)}}"
        f"to{{transform:rotate({m.head_deg:.1f}deg)}}}}"
        f"@keyframes g{k}{{0%,72%{{transform:rotate(0)}}"
        f"80%{{transform:rotate({m.gust_deg:.1f}deg)}}"
        f"88%{{transform:rotate({-m.gust_deg / 2:.1f}deg)}}"
        f"96%{{transform:rotate({m.gust_deg / 4:.1f}deg)}}100%{{transform:rotate(0)}}}}"
        f"@media (prefers-reduced-motion:reduce)"
        f"{{.w{k},.v{k},.g{k},.t{k}a,.t{k}b,.t{k}c{{animation:none}}}}"
    )
    return k, f"<style>{css}</style>"


def _stage_label(sp, stage: str) -> str:
    return stage_label(sp, stage)


def _check_stage(stage: str) -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage!r}; expected one of {STAGES}")


def _ground() -> str:
    """Soft ground shadow: a pale rim fading out around a deeper core under
    the stem. Footprint stays 26 wide so silhouettes keep their room."""
    return (
        f'<ellipse cx="60" cy="{SY + 2}" rx="26" ry="4" fill="var(--bed-line)"/>'
        f'<ellipse cx="60" cy="{SY + 1}" rx="16" ry="2.6" fill="var(--bed-edge)"/>'
    )


def _plant_body(sp, stage: str, k: int) -> str:
    tip = f"t{k}" if species_uses_tips(sp) else ""
    return f'<g class="g{k}"><g class="w{k}">{archetypes.draw(sp, stage, f"v{k}", tip)}</g></g>'


@cache
def plant_inner_svg(species_key: str, stage: str) -> str:
    """Style + ground + body, without the <svg> wrapper — for embedding in a
    nested ``<svg viewBox="0 0 W H">`` inside a larger drawing (the sandbox's
    top-view markers)."""
    sp = get_species(species_key)
    _check_stage(stage)
    k, style = _wind_style(species_key)
    return f"{style}{_ground()}{_plant_body(sp, stage, k)}"


@cache
def plant_svg(species_key: str, stage: str, size: int = 96) -> str:
    """One species at one growth stage. ``size`` is the width in px."""
    sp = get_species(species_key)
    _check_stage(stage)
    k, style = _wind_style(species_key)
    label = f"{sp.name} — {_stage_label(sp, stage)}"
    h = round(size * H / W)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{size}" height="{h}" role="img" aria-label="{label}">'
        f"<title>{label}</title>{style}{_ground()}{_plant_body(sp, stage, k)}</svg>"
    )


@cache
def _boxes() -> dict:
    return json.loads(Path(__file__).with_name("boxes.json").read_text(encoding="utf-8"))


def _thumb_box(species_key: str, stage: str) -> tuple[float, float, float]:
    """measure_box, read from the measures scripts/build_boxes.py keeps."""
    kept = _boxes().get(species_key, {}).get(stage)
    return tuple(kept) if kept else measure_box(species_key, stage)


@cache
def measure_box(species_key: str, stage: str) -> tuple[float, float, float]:
    """(x, y, side) of a square viewBox hugging the drawing plus its ground.

    The bounds come from rasterizing the body alone at half resolution, so
    small herbs fill their thumbnail instead of floating in an empty cell.
    """
    from saphi_art.raster import bbox, rasterize

    sp = get_species(species_key)
    body = _plant_body(sp, stage, 0)
    mask = rasterize(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">{body}</svg>', 60, 75
    )
    x0, y0, x1, y1 = (v * 2 for v in bbox(mask))
    x1, y1 = x1 + 2, max(y1 + 2, SY + 5)
    side = max(x1 - x0, y1 - y0) + 8
    side = max(side, 44)  # never zoom a seedling into a blur
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return round(cx - side / 2, 1), round(cy - side / 2, 1), round(side, 1)


@cache
def plant_thumb_svg(species_key: str, stage: str = "flor", size: int = 80) -> str:
    """Square thumbnail cropped to the plant's bounds (catalog lists)."""
    sp = get_species(species_key)
    _check_stage(stage)
    k, style = _wind_style(species_key)
    label = f"{sp.name} — {_stage_label(sp, stage)}"
    x, y, side = _thumb_box(species_key, stage)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:g} {y:g} {side:g} {side:g}" '
        f'width="{size}" height="{size}" role="img" aria-label="{label}">'
        f"<title>{label}</title>{style}{_ground()}{_plant_body(sp, stage, k)}</svg>"
    )
