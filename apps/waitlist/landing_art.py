"""The landing's root system: one continuous SVG drawn by scroll.

A cross-section of soil under the hero patio: a taproot winds down the
page and sends one rootlet toward each story caption; near the bottom a
rival plant's roots arrive from the side and tangle with it (the last
caption: two plants fighting underground).

Every stroke is a separate <path pathLength="1"> so the page CSS can draw
it with stroke-dashoffset. Each path carries its vertical window in the
drawing (--y0..--y1, viewBox units, top to bottom); the scroll timeline
(or the JS fallback) draws a path while the reading line crosses that
window, so the roots grow exactly as far as the reader has scrolled.

Pure data + string building: no Django imports, nothing user-supplied.
"""

import re
from dataclasses import dataclass
from functools import cache

VIEW_W, VIEW_H = 400, 1100

# Where each caption's rootlet ends (viewBox y); the template positions the
# five captions at these heights so the text sits at its root tip.
BEAT_Y = (178, 372, 548, 746, 935)
KNOT = (218, 935)


@dataclass(frozen=True)
class Segment:
    d: str
    width: float
    cls: str = "lv-root"

    @property
    def ys(self) -> list[float]:
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", self.d)]
        return nums[1::2]

    @property
    def y0(self) -> float:
        return min(self.ys)

    @property
    def y1(self) -> float:
        return max(self.ys)


_TAP = "lv-root"
_RIVAL = "lv-root lv-root-rival"
_HAIR = "lv-root lv-hair"

ROOT_SEGMENTS: tuple[Segment, ...] = (
    # taproot, thinning as it goes down
    Segment("M200 0C196 50 214 96 206 150", 6),
    Segment("M206 150C198 220 168 262 182 330", 5.2),
    Segment("M182 330C194 402 234 432 222 510", 4.6),
    Segment("M222 510C210 592 174 632 188 710", 4),
    Segment("M188 710C198 786 236 826 222 900", 3.4),
    Segment("M222 900C212 966 230 1010 212 1090", 2.4),
    # one rootlet toward each caption (left), with a finer fork
    Segment("M206 150C164 158 116 150 64 178", 2.6),
    Segment("M140 155C126 168 110 180 92 202", 1.2, _HAIR),
    Segment("M182 330C140 346 100 338 52 372", 2.4),
    Segment("M112 341C104 356 92 366 80 386", 1.1, _HAIR),
    Segment("M222 510C172 528 124 516 70 548", 2.4),
    Segment("M130 520C120 536 108 544 98 566", 1.1, _HAIR),
    Segment("M188 710C142 724 98 716 58 746", 2.2),
    Segment("M106 722C98 738 86 748 74 768", 1, _HAIR),
    # texture on the other side
    Segment("M206 150C250 170 300 160 350 196", 2.2),
    Segment("M182 330C230 352 280 336 336 380", 2),
    Segment("M222 510C262 532 300 528 338 560", 1.8),
    Segment("M200 60C214 70 226 74 240 90", 1, _HAIR),
    Segment("M196 250C182 262 170 268 156 284", 1, _HAIR),
    Segment("M228 450C244 462 256 470 270 488", 1, _HAIR),
    Segment("M196 640C182 652 170 660 160 676", 1, _HAIR),
    # the taproot curls into the fight
    Segment("M220 905C236 928 250 948 240 976C232 996 214 1000 200 1012", 1.6),
    # a rival plant's roots arrive from the side and cross the taproot
    Segment("M400 600C368 650 352 720 330 780", 4.4, _RIVAL),
    Segment("M352 700C366 716 376 722 392 740", 1, _RIVAL),
    Segment("M330 780C314 838 280 880 246 912", 3.6, _RIVAL),
    Segment("M300 850C312 866 318 878 322 898", 1, _RIVAL),
    Segment("M246 912C222 930 196 944 170 972", 2.8, _RIVAL),
    Segment("M170 972C150 990 130 1000 104 1030", 1.8, _RIVAL),
)

# deterministic pebbles: (x, y, r)
_PEBBLES = (
    (40, 90, 4),
    (330, 110, 3),
    (270, 250, 5),
    (60, 300, 3),
    (360, 440, 4),
    (30, 470, 3),
    (300, 640, 3),
    (120, 610, 5),
    (370, 860, 4),
    (60, 880, 3),
    (300, 1010, 5),
    (130, 1060, 3),
)


def _fmt(v: float) -> str:
    return f"{v:g}"


@cache
def roots_svg() -> str:
    """The full root cross-section, themed by the app's CSS tokens."""
    defs = (
        '<defs><linearGradient id="lv-soil" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" style="stop-color:var(--pot-soil)"/>'
        '<stop offset=".7" style="stop-color:var(--pot-soil);stop-opacity:.45"/>'
        '<stop offset="1" style="stop-color:var(--pot-soil);stop-opacity:0"/>'
        "</linearGradient></defs>"
    )
    # the same soil as the hero patio's band (pot-soil over bed), so the
    # cross-section reads as the ground opening right under the patio
    ground = (
        f'<rect width="{VIEW_W}" height="{VIEW_H}" fill="var(--bed)"/>'
        f'<rect class="lv-earth" width="{VIEW_W}" height="{VIEW_H}" fill="url(#lv-soil)"/>'
        + "".join(
            f'<path d="M0 {y}q100 -12 200 0t200 0" fill="none" '
            f'stroke="var(--bed-edge)" stroke-width="1" opacity=".5"/>'
            for y in (300, 620, 940)
        )
        + "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="var(--soil)" opacity=".13"/>'
            for x, y, r in _PEBBLES
        )
    )
    kx, ky = KNOT
    knot = (
        f'<g class="lv-knot" style="--y0:{ky - 40};--y1:{ky + 10}">'
        f'<circle cx="{kx}" cy="{ky}" r="46" fill="var(--crit-bg)"/>'
        f'<circle cx="{kx}" cy="{ky}" r="46" fill="none" stroke="var(--crit)" '
        f'stroke-width="1.6" stroke-dasharray="5 5" opacity=".7"/></g>'
    )
    paths = "".join(
        f'<path class="{s.cls}" d="{s.d}" stroke-width="{_fmt(s.width)}" pathLength="1" '
        f'style="--y0:{_fmt(s.y0)};--y1:{_fmt(s.y1)}"/>'
        for s in ROOT_SEGMENTS
    )
    tips = "".join(
        f'<circle class="lv-tip" cx="{x}" cy="{y}" r="3.4" style="--y0:{y - 30};--y1:{y}"/>'
        for x, y in ((64, 178), (52, 372), (70, 548), (58, 746))
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW_W} {VIEW_H}" '
        f'class="lv-roots-art" focusable="false" aria-hidden="true">'
        f'{defs}{ground}{knot}<g fill="none" stroke-linecap="round">{paths}</g>{tips}</svg>'
    )


def beat_tops() -> list[str]:
    """CSS percentages placing each caption at its rootlet tip."""
    return [f"{y / VIEW_H * 100:.1f}%" for y in BEAT_Y]
