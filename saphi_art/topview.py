"""Top-down species markers for the sandbox plan view.

Side art (saphi_art.render) reads upright; the plan view wants a
garden-plan symbol: the canopy seen from above — leaves radiating from
the plant's center inside a 64x64 box that the sandbox fits inside the
real footprint ellipse. Same conventions as the rest of saphi_art:
deterministic per species (crc32-seeded jitter, identical LCG stream as
archetypes), leaf_color carries identity, flower/fruit color is the
seasonal accent.

Recognizability is the contract: a beginner must never confuse species
at a glance, so each growth form gets a different silhouette — rosettes
(lettuce, strawberry), needle cushions (lavender), needle sprays
(rosemary), creeping mats (mint), strap/blade fans (grasses, alliums,
corn, agapanthus), feathery fountains (carrot), radial tufts (sage,
basil, fennel), sprawling lobed stars (squash), spiraling vines (beans,
passionflower, tomato) and mounded crowns for trees and shrubs
(round/spread/airy, with leaflets on the rim).
"""

import math
import zlib
from functools import cache

from saphi_art.descriptors import STAGES, Species, get_species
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
    arc: float = 360.0,
) -> str:
    """Leaves radiating outward, bases at ``base_r`` from center."""
    u = _rng(sp.key, salt)
    sh = shape or sp.leaf_shape
    out = []
    for i in range(n):
        a = a0 + i * arc / n + u(-13, 13)
        rad = math.radians(a)
        x, y = _C + base_r * math.cos(rad), _C + base_r * math.sin(rad)
        out.append(_tleaf(sp, sh, x, y, a + 90 + u(-9, 9), size * u(0.85, 1.12)))
    return "".join(out)


def _leaf_size(sp: Species, want_tip_r: float, base_r: float, shape: str | None = None) -> float:
    """Scale so leaf tips land near ``want_tip_r`` from the center."""
    return (want_tip_r - base_r) / _LEAF_LEN.get(_resolve(shape or sp.leaf_shape), 14)


def _accent_color(sp: Species, stage: str) -> str | None:
    """Seasonal accent: flower dots while flowering, fruit dots at harvest."""
    if stage == "flor":
        return sp.flower_color if sp.flower_shape != "none" else None
    if stage == "fruto":
        if sp.fruit_shape in _FRUITY:
            return sp.fruit_color
        if sp.flower_shape != "none":
            return sp.flower_color
    return None


def _accents(sp: Species, stage: str) -> str:
    """Small fruit/flower spots scattered on the canopy."""
    color = _accent_color(sp, stage)
    if color is None:
        return ""
    u = _rng(sp.key, f"acc:{stage}")
    n = 4
    dots = []
    for i in range(n):
        a = math.radians(i * 360 / n + u(-28, 28))
        r = u(11, 17)
        dots.append(
            f'<circle cx="{N(_C + r * math.cos(a))}" cy="{N(_C + r * math.sin(a))}"'
            f' r="{N(u(2.4, 3.1))}"/>'
        )
    return f'<g fill="{color}">{"".join(dots)}</g>'


def _rosette(sp: Species) -> str:
    """Flat rosette seen from above (lettuce, strawberry, agapanthus-ish)."""
    outer = _ring(sp, 8, 5, _leaf_size(sp, 30, 5), "r1")
    inner = _ring(sp, 5, 3, _leaf_size(sp, 18, 3), "r2", a0=36)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="4" fill="{_shade(sp.leaf_color, 0.7)}"/>'
    return outer + inner + core


def _cushion(sp: Species) -> str:
    """Low dense mound of fine needles (lavender): a solid-textured dome."""
    dark = _shade(sp.leaf_color, 0.82)
    dome = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="17" fill="{dark}"/>'
    outer = _ring(sp, 11, 14, _leaf_size(sp, 29, 14), "c1")
    mid = _ring(sp, 7, 8, _leaf_size(sp, 22, 8), "c2", a0=16)
    inner = _ring(sp, 4, 3, _leaf_size(sp, 14, 3), "c3", a0=40)
    return dome + outer + mid + inner


def _spray(sp: Species) -> str:
    """Upright woody spray (rosemary): few long needles, clear gaps."""
    u = _rng(sp.key, "stm")
    stems = []
    for a in (15, 85, 155, 225, 295):
        aa = math.radians(a + u(-8, 8))
        stems.append(
            f'<line x1="{N(_C)}" y1="{N(_C)}" x2="{N(_C + 24 * math.cos(aa))}"'
            f' y2="{N(_C + 24 * math.sin(aa))}"'
            f' stroke="{_shade(sp.leaf_color, 0.55)}" stroke-width="1.4"/>'
        )
    stems = "".join(stems)
    needles = _ring(sp, 9, 8, _leaf_size(sp, 30, 8) * 0.92, "s1", shape="needle")
    inner = _ring(sp, 6, 4, _leaf_size(sp, 19, 4) * 0.92, "s2", shape="needle", a0=30)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="3.4" fill="{_shade(sp.leaf_color, 0.6)}"/>'
    return stems + needles + inner + core


def _mat(sp: Species) -> str:
    """Creeping ground cover (mint): a low rug of many small leaf pairs."""
    u = _rng(sp.key, "mat")
    rug = (
        f'<ellipse cx="{N(_C)}" cy="{N(_C)}" rx="30" ry="9.5" fill="{_shade(sp.leaf_color, 0.8)}"/>'
    )
    out = [rug]
    for i in range(13):
        a = math.radians(i * 360 / 13 + u(-10, 10))
        r = 4 + (i % 4) * 6 + u(0, 2)
        x, y = _C + r * math.cos(a) * 1.15, _C + r * math.sin(a) * 0.5
        size = (0.5 + (i % 3) * 0.14) * 14 / _LEAF_LEN.get(_resolve(sp.leaf_shape), 14)
        out.append(_tleaf(sp, sp.leaf_shape, x, y, a * 57.29 + 90 + u(-20, 20), size * 0.62))
    return "".join(out)


def _fan(sp: Species) -> str:
    """Blades or straps radiating from a basal point (grasses, alliums, corn)."""
    if sp.leaf_shape == "linear" or sp.key == "allium-schoenoprasum":
        shape, n, want = "linear", 17, 30
    elif sp.archetype == "tall-crop":
        shape, n, want = "strap", 6, 30
    else:
        shape, n, want = "strap", 9, 29
    size = (want - 3) / _LEAF_LEN[shape]
    out = _ring(sp, n, 3, size, "fan", shape=shape)
    return out + f'<circle cx="{N(_C)}" cy="{N(_C)}" r="3.2" fill="{_shade(sp.leaf_color, 0.68)}"/>'


def _fronds(sp: Species) -> str:
    """Open fountain of fine fronds lying low (carrot top)."""
    out = _ring(sp, 6, 4, _leaf_size(sp, 30, 4), "fr", shape="feathery")
    out += _ring(sp, 4, 3, _leaf_size(sp, 22, 3), "fr2", shape="feathery", a0=45)
    return out + f'<circle cx="{N(_C)}" cy="{N(_C)}" r="2.8" fill="{_shade(sp.leaf_color, 0.7)}"/>'


def _tuft(sp: Species) -> str:
    """Dense radial tuft: narrow leaves in two rings (sage, basil, fennel)."""
    shape = (
        sp.leaf_shape
        if sp.leaf_shape
        in (
            "needle",
            "linear",
            "lanceolate",
            "feathery",
        )
        else "ovate"
    )
    # feathery fronds are composite markup — fewer leaves keep the marker light
    n_out, n_in = (7, 4) if shape == "feathery" else (8, 5)
    outer = _ring(sp, n_out, 6, (30 - 6) / _LEAF_LEN[shape], "t1", shape=shape)
    inner = _ring(sp, n_in, 3, (17 - 3) / _LEAF_LEN[shape], "t2", shape=shape, a0=26)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="3.4" fill="{_shade(sp.leaf_color, 0.7)}"/>'
    return outer + inner + core


def _sprawl(sp: Species) -> str:
    """Sprawling veg (squash family): big lobed leaves trailing one way —
    the runner habit reads as an asymmetric fan, not a shrub mound."""
    u = _rng(sp.key, "spr")
    out = []
    a0 = u(0, 360)
    n = 5
    for i in range(n):
        a = a0 - 65 + i * 32 + u(-10, 10)  # ~130-degree trailing fan
        rad = math.radians(a)
        base_r = u(2, 6)
        x, y = _C + base_r * math.cos(rad), _C + base_r * math.sin(rad)
        size = _leaf_size(sp, u(30, 32), base_r) * u(0.95, 1.1)
        out.append(_tleaf(sp, sp.leaf_shape, x, y, a + 90 + u(-12, 12), size))
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="4" fill="{_shade(sp.leaf_color, 0.68)}"/>'
    # a curling tendril running ahead of the fan keeps it vine-like
    a = math.radians(a0)
    tx, ty = _C + 28 * math.cos(a), _C + 28 * math.sin(a)
    tendril = (
        f'<path d="M{N(_C)} {N(_C)}Q{N((_C + tx) / 2 + 6)} {N((_C + ty) / 2 - 6)} {N(tx)} {N(ty)}"'
        f' fill="none" stroke="{_shade(sp.leaf_color, 0.75)}" stroke-width="1.1"/>'
    )
    return tendril + "".join(out) + core


def _vine(sp: Species) -> str:
    """Climbing/sprawling habit: leaves scattered along an opening spiral."""
    u = _rng(sp.key, "vine")
    out = []
    n = 8
    for i in range(n):
        a = i * 137.5  # golden angle keeps the spiral organic
        r = 4 + i * 3.1
        rad = math.radians(a)
        x, y = _C + r * math.cos(rad), _C + r * math.sin(rad)
        size = (0.9 + i * 0.09) * 15 / _LEAF_LEN.get(_resolve(sp.leaf_shape), 14)
        out.append(_tleaf(sp, sp.leaf_shape, x, y, a + 90 + u(-25, 25), size * u(0.9, 1.1)))
    return "".join(out)


def _canopy(sp: Species) -> str:
    """Mounded crown (trees, shrubs, veg bushes): lobed disc + rim leaflets."""
    u = _rng(sp.key, "can")
    lite, deep = _shade(sp.leaf_color, 1.14), _shade(sp.leaf_color, 0.76)
    n_lobes = {"round": 6, "spread": 7, "airy": 4}.get(sp.crown, 6)
    squish = "scale(1.7 .34)" if sp.crown == "spread" else ""
    lobes = []
    for i in range(n_lobes):
        a = math.radians(i * 360 / n_lobes + u(-18, 18))
        if sp.crown == "airy":
            r, rr = u(11, 15), u(5, 7)
        elif sp.crown == "spread":
            r, rr = u(10, 14), u(11, 14)
        else:
            r, rr = u(11, 14), u(12, 15)
        lobes.append(
            f'<circle cx="{N(_C + r * math.cos(a))}" cy="{N(_C + r * math.sin(a))}" r="{N(rr)}"/>'
        )
    if sp.leaf_shape == "trifoliate":
        rim_shape = "trifoliate"
    elif sp.leaf_shape == "pinnate":
        # bipinnate crowns (gleditsia) keep the fine frond edge; pinnate
        # crowns with oval leaflets (robinia) read as small ovals
        rim_shape = "feathery" if sp.crown == "airy" else "lanceolate"
    else:
        rim_shape = sp.leaf_shape
    rim_n, rim_tip, rim_base = (
        (7, 27, 14) if sp.crown == "airy" else (9, 28, 13) if sp.crown == "round" else (9, 30, 14)
    )
    rim = _ring(sp, rim_n, rim_base, _leaf_size(sp, rim_tip, rim_base), "rim", shape=rim_shape)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="{N(u(9, 11))}" fill="{deep}"/>'
    body = f'<g fill="{lite}">{"".join(lobes)}</g>' + rim + core
    # a spread crown squashes the whole drawing — lobes, rim and core —
    # into a wide ellipse, not just the mound underneath
    return (
        f'<g transform="translate({N(_C)} {N(_C)}){squish}translate({N(-_C)} {N(-_C)})">{body}</g>'
        if squish
        else body
    )


# --- demo-v3: plan symbols for the Argentine extension --------------------------


def _disc(x: float, y: float, r: float, color: str) -> str:
    return f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(r)}" fill="{color}"/>'


def _spokes(n: int, r0: float, r1: float, color: str, w: float, u, a0: float = 0.0) -> str:
    d = ""
    for i in range(n):
        a = math.radians(a0 + i * 360 / n + u(-6, 6))
        rr = r1 * u(0.85, 1.0)
        d += (
            f"M{N(_C + r0 * math.cos(a))} {N(_C + r0 * math.sin(a))}"
            f"L{N(_C + rr * math.cos(a))} {N(_C + rr * math.sin(a))}"
        )
    return (
        f'<path d="{d}" stroke="{color}" stroke-width="{N(w)}" fill="none" stroke-linecap="round"/>'
    )


def _column(sp: Species) -> str:
    """Columnar cactus from above: a ribbed disc plus two arm discs."""
    out = []
    for x, y, r in ((_C, _C, 12), (_C - 19, _C + 7, 7.5), (_C + 19, _C - 6, 7.5)):
        out.append(_disc(x, y, r, _shade(sp.leaf_color, 0.8)))
        out.append(_disc(x - r * 0.12, y - r * 0.12, r * 0.82, sp.leaf_color))
        d = "".join(
            f"M{N(x)} {N(y)}L{N(x + r * 0.8 * math.cos(a))} {N(y + r * 0.8 * math.sin(a))}"
            for a in (i * math.tau / 8 for i in range(8))
        )
        out.append(f'<path d="{d}" stroke="{_shade(sp.leaf_color, 1.3)}" stroke-width=".7"/>')
    return "".join(out)


def _pads(sp: Species) -> str:
    """Opuntia from above: pads stand edge-on, so they read as long thin
    ovals fanning out from the base."""
    u = _rng(sp.key, "pads")
    out = []
    for i in range(7):
        a = i * 360 / 7 + u(-12, 12)
        r = u(13, 18)
        x, y = _C + r * math.cos(math.radians(a)), _C + r * math.sin(math.radians(a))
        out.append(
            f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="{N(u(12, 15))}" ry="4"'
            f' transform="rotate({N(a)} {N(x)} {N(y)})"/>'
        )
    return f'<g fill="{sp.leaf_color}">{"".join(out)}</g>' + _disc(
        _C, _C, 5, _shade(sp.leaf_color, 0.75)
    )


def _vase(sp: Species) -> str:
    """Jarilla: thin stems radiating from a bare center, leaflets only on
    the outer half."""
    u = _rng(sp.key, "vase")
    out = _spokes(9, 3, 28, _shade(sp.leaf_color, 0.55), 1.1, u)
    dots = []
    for i in range(9):
        a = math.radians(i * 40 + u(-8, 8))
        for r in (19, 26):
            for side in (-1, 1):
                x = _C + r * math.cos(a) + side * 1.8 * -math.sin(a)
                y = _C + r * math.sin(a) + side * 1.8 * math.cos(a)
                dots.append(f'<circle cx="{N(x)}" cy="{N(y)}" r="1.5"/>')
    return out + f'<g fill="{sp.leaf_color}">{"".join(dots)}</g>'


def _broom(sp: Species) -> str:
    """Retamo: a dense spray of bright rods seen end-on from the center."""
    u = _rng(sp.key, "broom")
    return (
        _spokes(14, 5, 29, _shade(sp.leaf_color, 0.75), 1.2, u, 12)
        + _spokes(14, 4, 25, sp.leaf_color, 1.4, u)
        + _disc(_C, _C, 6, _shade(sp.leaf_color, 0.7))
    )


def _clumps(sp: Species) -> str:
    """Chañar: a small open crown of separate leafy clumps."""
    u = _rng(sp.key, "clumps")
    out = []
    for i in range(4):
        a = math.radians(i * 90 + 20 + u(-10, 10))
        x, y = _C + 18 * math.cos(a), _C + 18 * math.sin(a)
        out.append(_disc(x, y, 10, _shade(sp.leaf_color, 0.8)))
        out.append(_disc(x - 1.4, y - 1.4, 8, sp.leaf_color))
    return "".join(out) + _disc(_C, _C, 3.4, _shade(sp.leaf_color, 0.6))


def _bigleaf(sp: Species) -> str:
    """Eggplant: a few very large round leaves, gaps between them."""
    u = _rng(sp.key, "big")
    return _ring(sp, 4, 10, 1.6, "big", shape="round", a0=u(0, 90)) + _disc(
        _C, _C, 3, _shade(sp.leaf_color, 0.7)
    )


def _runner(sp: Species) -> str:
    """Winter squash: a runner crossing the plot with leaves along it."""
    stem = (
        f'<path d="M6 {N(_C + 8)}Q{N(_C)} {N(_C - 6)} 60 {N(_C + 2)}"'
        f' stroke="{_shade(sp.leaf_color, 0.6)}" stroke-width="1.6" fill="none"/>'
    )
    out = []
    for i, x in enumerate((10, 24, 38, 52)):
        y = _C + (6 if i % 2 else -6)
        out.append(leaf("lobed", sp.leaf_color, x, y, -90 if i % 2 else 90, 1.5))
    return stem + "".join(out)


def _dotmat(sp: Species, n: int = 58, r: float = 1.9, reach: float = 27) -> str:
    """Thyme: a fine felt of tiny separate leaves, no solid canopy."""
    dots = []
    for i in range(n):
        a = i * 2.39996
        rr = reach * math.sqrt((i + 0.5) / n)
        dots.append(
            f'<circle cx="{N(_C + rr * math.cos(a))}" cy="{N(_C + rr * math.sin(a))}" r="{N(r)}"/>'
        )
    return f'<g fill="{sp.leaf_color}">{"".join(dots)}</g>'


def _sprigs(sp: Species) -> str:
    """Salvia nativa: a loose dome of small leaf clusters with gaps."""
    return _dotmat(sp, 24, 3.6, 25) + _disc(_C, _C, 3, _shade(sp.leaf_color, 0.6))


# species whose plan symbol is chosen by name rather than by habit rules
_TOP_KIND = {
    "leucostele-terscheckii": "column",
    "opuntia-ficus-indica": "pads",
    "larrea-divaricata": "vase",
    "bulnesia-retama": "broom",
    "geoffroea-decorticans": "clumps",
    "solanum-melongena": "bigleaf",
    "cucurbita-maxima": "runner",
    "thymus-vulgaris": "dotmat",
    "capsicum-baccatum": "spikes",
    "prosopis-flexuosa": "fronds",
    "salvia-gilliesii": "sprigs",
    "allium-schoenoprasum": "fan",
}


def _kind(sp: Species) -> str:
    if sp.key in _TOP_KIND:
        return _TOP_KIND[sp.key]
    if sp.habit == "rosette":
        return "rosette"
    if sp.habit == "cushion":
        return "cushion"
    if sp.habit == "creeping" and sp.leaf_shape in ("ovate", "ovate-serrate", "round"):
        return "mat"
    if sp.leaf_shape == "needle":
        return "spray"
    if sp.archetype in ("grass", "tall-crop", "bulb-strap"):
        return "fan"
    if sp.archetype in ("climber", "veg-vine"):
        return "vine"
    if sp.archetype == "tree":
        return "canopy"
    if sp.leaf_shape == "lobed":
        return "sprawl"
    if sp.archetype == "veg-root":
        return "fronds"
    if sp.archetype in ("aromatic", "perennial"):
        return "tuft"
    return "canopy"


_DRAWERS = {
    "rosette": _rosette,
    "cushion": _cushion,
    "spray": _spray,
    "mat": _mat,
    "fan": _fan,
    "fronds": _fronds,
    "tuft": _tuft,
    "sprawl": _sprawl,
    "vine": _vine,
    "canopy": _canopy,
    "column": _column,
    "pads": _pads,
    "vase": _vase,
    "broom": _broom,
    "clumps": _clumps,
    "bigleaf": _bigleaf,
    "runner": _runner,
    "dotmat": _dotmat,
    "sprigs": _sprigs,
    "spikes": lambda sp: (
        _ring(sp, 6, 4, 1.85, "spk", shape="lanceolate")
        + _disc(_C, _C, 3, _shade(sp.leaf_color, 0.7))
    ),
}


@cache
def top_marker_inner_svg(species_key: str, stage: str = "fruto") -> str:
    """Canopy-from-above inner markup for a ``<svg viewBox="0 0 64 64">``.

    ``stage`` picks the seasonal accent: flower dots while flowering,
    fruit dots at harvest, plain foliage while young.
    """
    sp = get_species(species_key)
    if stage not in STAGES:
        stage = "fruto"
    return _DRAWERS[_kind(sp)](sp) + _accents(sp, stage)


@cache
def top_marker_parts(species_key: str) -> dict:
    """Marker split for the sandbox payload: canopy body plus one accent
    fragment per growth stage, so the client can swap the accent without
    shipping four full markers per species."""
    sp = get_species(species_key)
    body = _DRAWERS[_kind(sp)](sp)
    return {
        "base": body,
        "acc": {stage: _accents(sp, stage) for stage in STAGES},
    }
