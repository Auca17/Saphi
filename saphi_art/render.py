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
    dur1 = 3.6 + (h % 15) / 10
    dur2 = 2.4 + (h % 11) / 10
    d1 = -(h % 40) / 10
    d2 = -((h >> 4) % 40) / 10
    css = (
        f".w{k}{{transform-box:fill-box;transform-origin:50% 100%;"
        f"animation:a{k} {dur1:.1f}s ease-in-out {d1:.1f}s infinite alternate}}"
        f".v{k}{{transform-box:fill-box;transform-origin:50% 100%;"
        f"animation:b{k} {dur2:.1f}s ease-in-out {d2:.1f}s infinite alternate}}"
        f"@keyframes a{k}{{from{{transform:rotate(-1.4deg)}}to{{transform:rotate(1.6deg)}}}}"
        f"@keyframes b{k}{{from{{transform:rotate(-2.1deg)}}to{{transform:rotate(2.5deg)}}}}"
        f"@media (prefers-reduced-motion:reduce){{.w{k},.v{k}{{animation:none}}}}"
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
    return f'<g class="w{k}">{archetypes.draw(sp, stage, f"v{k}")}</g>'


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
