"""Top-down species markers for the sandbox plan view.

Side art (saphi_art.render) reads upright; the plan view wants a
garden-plan symbol: the canopy seen from above — leaves radiating from
the plant's center inside a 64x64 box that the sandbox fits inside the
real footprint ellipse. Same conventions as the rest of saphi_art:
deterministic per species (crc32-seeded jitter, identical LCG stream as
archetypes), leaf_color carries identity, flower/fruit color is the
seasonal accent.
"""

import math
import zlib
from functools import cache

from saphi_art.descriptors import Species, get_species
from saphi_art.parts import N, leaf

TOP_D = 64  # viewBox is 0 0 64 64, plant centered on 32,32
_C = TOP_D / 2

# fruit shapes that read as harvest spots from above
_FRUITY = {
    "round",
    "blocky",
    "elongated",
    "ear",
    "pod",
    "berry",
    "bulb-shoulder",
    "root-shoulder",
}

# rough unscaled length of each leaf primitive (see parts.LEAF_PATHS);
# composite shapes resolve to cheaper stand-ins (see _resolve) before sizing
_LEAF_LEN = {
    "needle": 14,
    "linear": 17,
    "lanceolate": 14,
    "ovate": 14,
    "ovate-serrate": 14,
    "round": 14,
    "lobed": 15,
    "strap": 23,
    "pinnate": 18,
    "trifoliate": 9,
    "feathery": 18,
}


def _resolve(shape: str) -> str:
    """Composite leaf shapes drawn small get compact top-view stand-ins:
    a pinnate leaf reads as a sprig, a trifoliate as a mini trefoil."""
    return {"pinnate": "feathery"}.get(shape, shape)


def _tleaf(sp: Species, shape: str, x: float, y: float, ang: float, s: float) -> str:
    if shape == "trifoliate":
        tr = f'transform="translate({N(x)} {N(y)})rotate({N(ang)})scale({N(s)})"'
        return (
            f'<g fill="{sp.leaf_color}" {tr}>'
            '<circle cx="-2.8" cy="-4.4" r="2.8"/>'
            '<circle cx="2.8" cy="-4.4" r="2.8"/>'
            '<circle cy="-6.6" r="3"/></g>'
        )
    return leaf(_resolve(shape), sp.leaf_color, x, y, ang, s)


def _rng(key: str, salt: str):
    """Deterministic jitter stream (same LCG as archetypes._rng)."""
    x = zlib.crc32(f"{key}:top:{salt}".encode())

    def u(a: float = 0.0, b: float = 1.0) -> float:
        nonlocal x
        x = (x * 1103515245 + 12345) % 2**31
        return a + (b - a) * x / 2**31

    return u


def _shade(hex_color: str, k: float) -> str:
    """Scale #RRGGBB toward black (k<1) or white (k>1)."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    t = min(k, 2.0)
    if t <= 1:
        r, g, b = (round(v * t) for v in (r, g, b))
    else:
        r, g, b = (round(v + (255 - v) * (t - 1)) for v in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def _ring(
    sp: Species,
    n: int,
    base_r: float,
    size: float,
    salt: str,
    shape: str | None = None,
    a0: float = 0.0,
) -> str:
    """Leaves radiating outward, bases at ``base_r`` from center."""
    u = _rng(sp.key, salt)
    sh = shape or sp.leaf_shape
    out = []
    for i in range(n):
        a = a0 + i * 360 / n + u(-13, 13)
        rad = math.radians(a)
        x, y = _C + base_r * math.cos(rad), _C + base_r * math.sin(rad)
        out.append(_tleaf(sp, sh, x, y, a + 90 + u(-9, 9), size * u(0.85, 1.12)))
    return "".join(out)


def _leaf_size(sp: Species, want_tip_r: float, base_r: float, shape: str | None = None) -> float:
    """Scale so leaf tips land near ``want_tip_r`` from the center."""
    return (want_tip_r - base_r) / _LEAF_LEN.get(_resolve(shape or sp.leaf_shape), 14)


def _accent_color(sp: Species) -> str | None:
    if sp.fruit_shape in _FRUITY:
        return sp.fruit_color
    if sp.flower_shape != "none":
        return sp.flower_color
    return None


def _accents(sp: Species) -> str:
    """Small fruit/flower spots scattered on the canopy."""
    color = _accent_color(sp)
    if color is None:
        return ""
    u = _rng(sp.key, "acc")
    n = 4
    dots = []
    for i in range(n):
        a = math.radians(i * 360 / n + u(-28, 28))
        r = u(11, 17)
        dots.append(
            f'<circle cx="{N(_C + r * math.cos(a))}" cy="{N(_C + r * math.sin(a))}"'
            f' r="{N(u(2.2, 2.9))}"/>'
        )
    return f'<g fill="{color}">{"".join(dots)}</g>'


def _rosette(sp: Species) -> str:
    """Flat rosette seen from above (lettuce, strawberry, agapanthus-ish)."""
    outer = _ring(sp, 8, 5, _leaf_size(sp, 27, 5), "r1")
    inner = _ring(sp, 5, 3, _leaf_size(sp, 17, 3), "r2", a0=36)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="4" fill="{_shade(sp.leaf_color, 0.7)}"/>'
    return outer + inner + core


def _fan(sp: Species) -> str:
    """Blades or straps radiating from a basal point (grasses, alliums, corn)."""
    shape = (
        "linear"
        if sp.leaf_shape == "linear"
        else ("feathery" if sp.leaf_shape == "feathery" else "strap")
    )
    n = {"linear": 15, "feathery": 11, "strap": 8}[shape]
    want = 28 if shape != "strap" else 27
    size = (want - 3) / _LEAF_LEN[shape]
    out = _ring(sp, n, 3, size, "fan", shape=shape)
    return out + f'<circle cx="{N(_C)}" cy="{N(_C)}" r="3.2" fill="{_shade(sp.leaf_color, 0.68)}"/>'


def _tuft(sp: Species) -> str:
    """Dense radial tuft: narrow leaves in two rings (aromatics, perennials)."""
    shape = (
        sp.leaf_shape
        if sp.leaf_shape
        in (
            "needle",
            "linear",
            "lanceolate",
            "feathery",
        )
        else "lanceolate"
    )
    outer = _ring(sp, 11, 5, (26 - 5) / _LEAF_LEN[shape], "t1", shape=shape)
    inner = _ring(sp, 7, 3, (16 - 3) / _LEAF_LEN[shape], "t2", shape=shape, a0=26)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="3.4" fill="{_shade(sp.leaf_color, 0.7)}"/>'
    return outer + inner + core


def _vine(sp: Species) -> str:
    """Climbing/sprawling habit: leaves scattered along an opening spiral."""
    u = _rng(sp.key, "vine")
    out = []
    n = 8
    for i in range(n):
        a = i * 137.5  # golden angle keeps the spiral organic
        r = 4 + i * 2.8
        rad = math.radians(a)
        x, y = _C + r * math.cos(rad), _C + r * math.sin(rad)
        size = (0.9 + i * 0.09) * 14 / _LEAF_LEN.get(_resolve(sp.leaf_shape), 14)
        out.append(_tleaf(sp, sp.leaf_shape, x, y, a + 90 + u(-25, 25), size * u(0.9, 1.1)))
    return "".join(out)


def _canopy(sp: Species) -> str:
    """Mounded canopy (trees, shrubs, veg bushes): lobed disc + rim leaves."""
    u = _rng(sp.key, "can")
    lite, deep = _shade(sp.leaf_color, 1.14), _shade(sp.leaf_color, 0.76)
    n_lobes = {"round": 5, "spread": 6, "airy": 4}.get(sp.crown, 5)
    squish = "scale(1.16 .86)" if sp.crown == "spread" else ""
    lobes = []
    for i in range(n_lobes):
        a = math.radians(i * 360 / n_lobes + u(-18, 18))
        r = u(8.5, 12)
        rr = u(8.5, 11.5) if sp.crown != "airy" else u(6.5, 9)
        lobes.append(
            f'<circle cx="{N(_C + r * math.cos(a))}" cy="{N(_C + r * math.sin(a))}" r="{N(rr)}"/>'
        )
    tr = (
        f' transform="translate({N(_C)} {N(_C)}){squish}translate({N(-_C)} {N(-_C)})"'
        if squish
        else ""
    )
    body = f'<g fill="{lite}"{tr}>{"".join(lobes)}</g>'
    rim_shape = sp.leaf_shape if sp.leaf_shape != "trifoliate" else "ovate"
    rim = _ring(sp, 9, 13, _leaf_size(sp, 25, 13) * 0.8, "rim", shape=rim_shape)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="{N(u(9, 11))}" fill="{deep}"/>'
    return body + rim + core


def _kind(sp: Species) -> str:
    if sp.habit == "rosette":
        return "rosette"
    if sp.archetype in ("grass", "tall-crop", "bulb-strap") or sp.leaf_shape == "feathery":
        return "fan"
    if sp.archetype in ("climber", "veg-vine"):
        return "vine"
    if sp.archetype in ("aromatic", "perennial") or sp.leaf_shape == "needle":
        return "tuft"
    return "canopy"


_DRAWERS = {
    "rosette": _rosette,
    "fan": _fan,
    "tuft": _tuft,
    "vine": _vine,
    "canopy": _canopy,
}


@cache
def top_marker_inner_svg(species_key: str) -> str:
    """Canopy-from-above inner markup for a ``<svg viewBox="0 0 64 64">``.

    Mature form: the marker is the plan-view identity, so it always draws
    the fruto-stage accent (fruit spots for edibles, flower color for
    ornamentals, nothing for plain foliage).
    """
    sp = get_species(species_key)
    return _DRAWERS[_kind(sp)](sp) + _accents(sp)
