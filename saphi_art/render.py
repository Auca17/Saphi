"""Public SVG API: plant_svg.

Output is deterministic (seeded per species), self-contained (inline
<style>, no external assets), accessible (<title> + role="img"), and
themed through the app's CSS custom properties so light/dark just work.
Wind is CSS-only: a small rotate around the stem base, phased per species
so plants do not sway in sync, and fully disabled under
prefers-reduced-motion.
"""

import zlib
from functools import cache

from saphi_art import archetypes
from saphi_art.descriptors import STAGES, get_species, stage_label

W, H, SY = 120, 150, 136


def _phase(key: str) -> int:
    return zlib.crc32(key.encode())


def _wind_style(key: str) -> tuple[int, str]:
    """(suffix, <style>) — deterministic per-species sway phase/duration."""
    h = _phase(key)
    k = h % 997
    dur1 = 3.6 + (h % 15) / 10        # base sway
    durg = 8.0 + ((h >> 6) % 61) / 10  # gust period, ~8-14 s
    d1 = -(h % 40) / 10
    d2 = d1 - 0.5                      # bloom head trails the stem
    dg = -((h >> 12) % 100) / 10       # desync gusts across species
    css = (
        f".w{k},.v{k},.g{k}{{transform-box:fill-box;transform-origin:50% 100%}}"
        f".w{k}{{animation:a{k} {dur1:.1f}s ease-in-out {d1:.1f}s infinite alternate}}"
        f".v{k}{{animation:b{k} {dur1:.1f}s ease-in-out {d2:.1f}s infinite alternate}}"
        f".g{k}{{animation:g{k} {durg:.1f}s ease-in-out {dg:.1f}s infinite}}"
        f"@keyframes a{k}{{from{{transform:rotate(-1.4deg)}}to{{transform:rotate(1.6deg)}}}}"
        f"@keyframes b{k}{{from{{transform:rotate(-2.1deg)}}to{{transform:rotate(2.5deg)}}}}"
        f"@keyframes g{k}{{0%,72%{{transform:rotate(0)}}80%{{transform:rotate(3.2deg)}}"
        f"88%{{transform:rotate(-1.7deg)}}96%{{transform:rotate(.8deg)}}100%{{transform:rotate(0)}}}}"
        f"@media (prefers-reduced-motion:reduce){{.w{k},.v{k},.g{k}{{animation:none}}}}"
    )
    return k, f"<style>{css}</style>"


def _stage_label(sp, stage: str) -> str:
    return stage_label(sp, stage)


def _check_stage(stage: str) -> None:
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage!r}; expected one of {STAGES}")


def _ground() -> str:
    return (
        f'<ellipse cx="60" cy="{SY + 2}" rx="26" ry="4" fill="var(--bed-edge)"/>'
        f'<ellipse cx="60" cy="{SY + 1}" rx="15" ry="2.4" fill="var(--bed-line)"/>'
    )


def _plant_body(sp, stage: str, k: int) -> str:
    return (
        f'<g class="g{k}"><g class="w{k}">'
        f'{archetypes.draw(sp, stage, f"v{k}")}</g></g>'
    )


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
