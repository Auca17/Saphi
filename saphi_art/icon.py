"""The drawing that names a plant on the plan and its thumbnails.

Seen from the side, as in the catalog; a crop shows what you pick from it (a
tomato, not the tomato plant). The coloured square around it carries the size
and the position, so the icon only has to be recognised.
"""

import re
from functools import cache
from pathlib import Path

from .render import _ground, _plant_body, _thumb_box, _wind_style, get_species

PRODUCE = Path(__file__).resolve().parent.parent / "static" / "produce"
PRODUCE_BOX = "0 0 64 64"
# A fruit as wide as its tree reads as a giant fruit: past this share of the
# plan (or this many pixels on it, in sandbox.js) the icon stops growing.
PRODUCE_MAX = 0.2

_GRADIENT = re.compile(r'<radialGradient id="(\w+)".*?</radialGradient>', re.S)


@cache
def produce_keys() -> frozenset[str]:
    """Species with a produce drawing (scripts/build_produce.py)."""
    return frozenset(p.stem for p in PRODUCE.glob("*.svg"))


@cache
def _mix(a: str, b: str) -> str:
    pairs = ((int(a[i : i + 2], 16), int(b[i : i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{(p + q) // 2:02X}" for p, q in pairs)


@cache
def _produce(key: str, flat: bool) -> str:
    svg = (PRODUCE / f"{key}.svg").read_text(encoding="utf-8")
    body = svg[svg.index(">") + 1 : svg.rindex("</svg>")]
    if flat:
        # the postal's PNG rasterizer has no gradients: a tone between
        # the middle and the edge, so a pale garlic still shows on the bed
        for m in _GRADIENT.finditer(body):
            stops = re.findall(r'stop-color="(#\w+)"', m[0])
            body = body.replace(f"url(#{m[1]})", _mix(stops[len(stops) // 2], stops[-1]))
        return re.sub(r"<defs>.*?</defs>", "", body, flags=re.S)
    # every file calls its gradients g0, g1...: inlined together they would clash
    return re.sub(r'(id="|url\(#)(g\d+)', rf"\1{key}-\2", body)


@cache
def side_box(key: str, stage: str = "fruto") -> str:
    """viewBox of the square that hugs the side drawing."""
    x, y, side = _thumb_box(key, stage)
    return f"{x:g} {y:g} {side:g} {side:g}"


@cache
def plant_icon(
    key: str, stage: str = "fruto", *, flat: bool = False, produce: bool = True
) -> tuple[str, str]:
    """(viewBox, inner SVG), still and self-contained."""
    if produce and key in produce_keys():
        return PRODUCE_BOX, _produce(key, flat)
    k, _style = _wind_style(key)
    return side_box(key, stage), _ground() + _plant_body(get_species(key), stage, k)
