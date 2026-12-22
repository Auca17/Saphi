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
agapanthus), arching ribbon sprays under a tassel (corn), feathery
fountains (carrot), radial tufts (sage, basil, fennel), sprawling lobed
stars (squash), spiraling vines (beans, passionflower, tomato) and
mounded crowns for trees and shrubs (round/spread/airy, with leaflets
on the rim; orchard vases open in the middle, olives in silver clumps,
pepper trees fringed with hanging fronds).
"""

import math
import re
import zlib
from functools import cache

from saphi_art.descriptors import STAGES, Species, get_species
from saphi_art.ink import blade
from saphi_art.parts import LEAF_PATHS, N, leaf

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


_TOK = re.compile(r"[A-Za-z]|-?\d*\.?\d+")
_PAIRS = {"M": 1, "L": 1, "Q": 2, "C": 3}


def _bake(d: str, x: float, y: float, ang: float, s: float) -> str:
    """A local leaf path (absolute M/L/Q/C/H/V/Z) with its
    translate-rotate-scale baked into the coordinates, written with
    relative segments (``l``/``q``/``c``): one short ``d`` per leaf instead
    of the full shape plus a transform attribute, so a ring of leaves
    merges into a single ``<path>`` (see ``_merge``)."""
    ca, sa = math.cos(math.radians(ang)) * s, math.sin(math.radians(ang)) * s
    out: list[str] = []
    cmd, nums = "M", []
    cur = (0.0, 0.0)  # current point in the leaf's local frame
    last = start = (0.0, 0.0)  # rounded absolute pen position, subpath start

    def ab(px: float, py: float) -> tuple[float, float]:
        return float(N(x + px * ca - py * sa)), float(N(y + px * sa + py * ca))

    def seg(c: str, pts: list[tuple[float, float]]) -> None:
        nonlocal last, start
        absolute = [ab(*q) for q in pts]
        if c == "M":
            out.append(f"M{N(absolute[0][0])} {N(absolute[0][1])}")
            last = start = absolute[0]
            return
        rel = " ".join(f"{N(px - last[0])} {N(py - last[1])}" for px, py in absolute)
        out.append(c.lower() + rel)
        last = absolute[-1]

    def flush() -> None:
        nonlocal cur
        if cmd in ("H", "V"):
            for v in nums:
                cur = (v, cur[1]) if cmd == "H" else (cur[0], v)
                seg("L", [cur])
            return
        k = _PAIRS.get(cmd, 1)
        for i in range(0, len(nums) - 2 * k + 1, 2 * k):
            pts = [(nums[i + j], nums[i + j + 1]) for j in range(0, 2 * k, 2)]
            seg("L" if cmd == "M" and i else cmd, pts)
            cur = pts[-1]

    for tok in _TOK.findall(d):
        if tok.isalpha():
            if nums:
                flush()
            if tok in "Zz":
                out.append("z")
                last = start
            cmd, nums = tok.upper(), []
        else:
            nums.append(float(tok))
    if nums:
        flush()
    # "0.4" -> ".4" and " -" -> "-": the shortest path text SVG accepts
    return _LEAD0.sub(".", "".join(out)).replace(" -", "-")


_LEAD0 = re.compile(r"(?<![\d.])0\.")


def _edge(color: str) -> str:
    """Leaf outline: the leaf's own color in shadow, so overlapping leaves
    read as layers instead of one flat blot."""
    return _shade(color, 0.62)


def _tleaf(
    sp: Species, shape: str, x: float, y: float, ang: float, s: float, color: str | None = None
) -> str:
    c = color or sp.leaf_color
    shape = _resolve(shape)
    path = _TOP_PATHS.get(shape) or LEAF_PATHS.get(shape)
    if path is None:
        return leaf(shape, c, x, y, ang, s)
    d = _bake(path, x, y, ang, s)
    if shape in _STROKED:
        # one width per ring (rounded) so a ring still merges into one path
        return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{N(round(s * 4.5) / 5)}"/>'
    return f'<path d="{d}" fill="{c}" stroke="{_edge(c)}" stroke-width=".5"/>'


# top-view-only outlines: a clover for trifoliate leaves; a spoon on its
# stalk (spinach); a deeply cut, ladder-like leaf (rocket); a broad leaf
# with a long stalk (beet); a heart with pointed lobes (cucumber); a pair
# of round leaflets (pea)
_TOP_PATHS = {
    "trifoliate": "M0 0Q-6-2-5.4-5.6Q-3.6-8-1-6Q-1.6-9.6 0-9.6Q1.6-9.6 1-6Q3.6-8 5.4-5.6Q6-2 0 0Z",
    "spoon": "M-.6 0L-.7-5Q-5-6-4.6-10.6Q-3.6-14.6 0-14.6Q3.6-14.6 4.6-10.6Q5-6 .7-5L.6 0Z",
    "runcinate": "M-.6 0L-.9-3-2.8-2.8-1.5-5.2-3.5-5.8-1.9-8.4-3.4-9.8-1.9-12.4Q-1.5-15.6 0-16"
    "Q1.5-15.6 1.9-12.4L3.4-9.8 1.9-8.4 3.5-5.8 1.5-5.2 2.8-2.8.9-3 .6 0Z",
    "chard": "M-.7 0L-.8-6Q-5.4-7-5.4-12Q-4.8-17 0-17.6Q4.8-17 5.4-12Q5.4-7 .8-6L.7 0Z",
    "heart": "M0 0Q-3-1-6.4-2.4L-4.6-5.4-7.2-8.6-3.6-9Q-2.4-12.6 0-14Q2.4-12.6 3.6-9"
    "L7.2-8.6 4.6-5.4 6.4-2.4Q3-1 0 0Z",
    "pair": "M0 0Q-4.6-.6-5-3.6Q-4.6-6.6-1.4-5.4L-.4-2.6ZM0 0Q4.6-.6 5-3.6Q4.6-6.6 1.4-5.4L.4-2.6Z",
    # a broad squash leaf with five round lobes; a potato leaf: a big end
    # leaflet over a pair of smaller ones
    "squash": "M0 0Q-4-1-7-3.6L-5.4-6-8-9.6-4.4-10.4Q-3-14.6 0-15Q3-14.6 4.4-10.4L8-9.6 5.4-6"
    " 7-3.6Q4-1 0 0Z",
    "potato": "M0 0L-.5-9Q-6-13 0-18Q6-13 .5-9ZM0-4Q-3-9-7-8Q-5-3 0-4ZM0-4Q3-9 7-8Q5-3 0-4Z",
    # a fine frond: a midrib with four pairs of pinnae, drawn as a stroke
    "feathery": "M0 0V-18M0-3-3-6M0-3 3-6M0-7-3-10M0-7 3-10M0-11-2.4-14M0-11 2.4-14M0-14-1.8-17"
    "M0-14 1.8-17",
    # a hanging pepper-tree frond: a midrib with three pairs of leaflets
    "drape": "M0 0V-18M0-5-3-8M0-5 3-8M0-10-3-13M0-10 3-13M0-15-2-17M0-15 2-17",
}
_STROKED = {"feathery", "drape"}
_LEAF_LEN.update(
    {
        "drape": 18,
        "trifoliate": 9.6,
        "spoon": 14.6,
        "runcinate": 16,
        "chard": 17.6,
        "heart": 14,
        "pair": 6,
        "squash": 15,
        "potato": 18,
    }
)

_PATH = re.compile(r'<path d="([^"]*)"([^>]*)/>')


def _merge(svg: str) -> str:
    """Join consecutive ``<path>`` elements that share every attribute but
    ``d`` (same fill, stroke...) into one element: same pixels, a fraction
    of the markup."""
    out: list[str] = []
    last_attrs = None
    pos = 0
    for m in _PATH.finditer(svg):
        if m.start() != pos:  # something else sits between: no merge across it
            out.append(svg[pos : m.start()])
            last_attrs = None
        d, attrs = m.group(1), m.group(2)
        if attrs == last_attrs:
            prev = out.pop()
            out.append(prev[: prev.index('"', 9)] + d + prev[prev.index('"', 9) :])
        else:
            out.append(m.group(0))
            last_attrs = attrs
        pos = m.end()
    out.append(svg[pos:])
    return "".join(out)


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
    tone: float = 1.0,
) -> str:
    """Leaves radiating outward, bases at ``base_r`` from center.

    ``tone`` shades the ring: outer rings sit lower and darker, inner rings
    catch more light — the plant reads as a mound, not a flat stamp."""
    u = _rng(sp.key, salt)
    sh = shape or sp.leaf_shape
    color = _shade(sp.leaf_color, tone) if tone != 1.0 else sp.leaf_color
    out = []
    for i in range(n):
        a = a0 + i * arc / n + u(-13, 13)
        rad = math.radians(a)
        x, y = _C + base_r * math.cos(rad), _C + base_r * math.sin(rad)
        out.append(_tleaf(sp, sh, x, y, a + 90 + u(-9, 9), size * u(0.85, 1.12), color))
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


# trees that bloom all over before their leaves (a violet jacaranda)
_COVER_BLOOM = {"jacaranda-mimosifolia"}

# flowers that read as open petals from above; the rest (spikes, umbels,
# whorls, globes...) are clusters of small florets and stay dots
_OPEN_FLOWERS = {"star", "cup", "trumpet", "complex", "pea"}


def _accents(sp: Species, stage: str) -> str:
    """Seasonal accents on the canopy: open flowers while flowering (tiny
    spikes and umbels stay dots), fruit with a glint at harvest, and the
    shoulder of a root crop peeking out of the soil at its center."""
    if sp.key in _ACCENTS_BY_KEY:
        return _ACCENTS_BY_KEY[sp.key](sp, stage)
    return _default_accents(sp, stage)


def _default_accents(sp: Species, stage: str) -> str:
    color = _accent_color(sp, stage)
    if color is None:
        return ""
    u = _rng(sp.key, f"acc:{stage}")
    fruit = stage == "fruto" and sp.fruit_shape in _FRUITY
    if fruit and sp.fruit_shape in ("root-shoulder", "bulb-shoulder"):
        r = 6.2
        return (
            f'<circle cx="{N(_C)}" cy="{N(_C)}" r="{N(r)}" fill="{color}"'
            f' stroke="{_shade(color, 0.6)}" stroke-width=".8"/>'
            f'<circle cx="{N(_C - 2)}" cy="{N(_C - 2.2)}" r="1.6" fill="{_shade(color, 1.45)}"/>'
        )
    spots = []
    n_spots = 9 if stage == "flor" and sp.key in _COVER_BLOOM else 4
    for i in range(n_spots):
        a = math.radians(i * 360 / n_spots + u(-28, 28))
        rr = u(11, 17) if n_spots == 4 else u(5, 20)
        spots.append((_C + rr * math.cos(a), _C + rr * math.sin(a), u(2.4, 3.1)))
    if fruit and sp.fruit_shape in ("elongated", "pod"):
        body = "".join(
            f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="{N(r * 1.7)}" ry="{N(r * 0.62)}"'
            f' transform="rotate({N(u(0, 180))} {N(x)} {N(y)})"/>'
            for x, y, r in spots
        )
        return f'<g fill="{color}" stroke="{_shade(color, 0.6)}" stroke-width=".6">{body}</g>'
    if fruit:
        body = "".join(f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(r)}"/>' for x, y, r in spots)
        glint = "".join(
            f'<circle cx="{N(x - r * 0.35)}" cy="{N(y - r * 0.38)}" r="{N(r * 0.34)}"/>'
            for x, y, r in spots[:2]
        )
        return (
            f'<g fill="{color}" stroke="{_shade(color, 0.6)}" stroke-width=".6">{body}</g>'
            f'<g fill="{_shade(color, 1.5)}">{glint}</g>'
        )
    if sp.flower_shape in ("mophead", "globe"):
        # round heads of tiny florets: a pom-pom with a lit side
        heads = "".join(f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(r)}"/>' for x, y, r in spots)
        lit = "".join(
            f'<circle cx="{N(x - r * 0.3)}" cy="{N(y - r * 0.3)}" r="{N(r * 0.45)}"/>'
            for x, y, r in spots
        )
        return f'<g fill="{_shade(color, 0.8)}">{heads}</g><g fill="{_shade(color, 1.3)}">{lit}</g>'
    if sp.flower_shape not in _OPEN_FLOWERS:
        dots = "".join(
            f'<circle cx="{N(x + dx)}" cy="{N(y + dy)}" r="{N(r * 0.55)}"/>'
            for x, y, r in spots
            for dx, dy in ((0, 0), (1.9, 1.4))
        )
        return f'<g fill="{color}">{dots}</g>'
    # an open flower: a ring of five round petals (a dashed, round-capped
    # stroke) around a warm eye — a few bytes per flower
    rr = sum(r for _, _, r in spots) / len(spots) * 0.62
    circ = 2 * math.pi * rr
    ring = "".join(f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(rr)}"/>' for x, y, _ in spots)
    eye = "#8A5A10" if color.upper() in ("#F2D84A", "#E8C43A", "#F2C14E") else "#E8C43A"
    centers = "".join(f'<circle cx="{N(x)}" cy="{N(y)}" r="{N(rr * 0.55)}"/>' for x, y, _ in spots)
    return (
        f'<g fill="none" stroke="{color}" stroke-width="{N(rr * 1.5)}" stroke-linecap="round"'
        f' stroke-dasharray="{N(circ / 5 * 0.3)} {N(circ / 5 * 0.7)}">{ring}</g>'
        f'<g fill="{eye}">{centers}</g>'
    )


def _rosette(sp: Species) -> str:
    """Flat rosette seen from above (lettuce, strawberry, agapanthus-ish)."""
    outer = _ring(sp, 8, 5, _leaf_size(sp, 30, 5), "r1")
    inner = _ring(sp, 5, 3, _leaf_size(sp, 18, 3), "r2", a0=36)
    core = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="4" fill="{_shade(sp.leaf_color, 0.7)}"/>'
    return outer + inner + core


def _cushion(sp: Species) -> str:
    """Low dense mound of fine needles (lavender): a solid-textured dome."""
    dark = _shade(sp.leaf_color, 0.82)
    dome = f'<circle cx="{N(_C)}" cy="{N(_C)}" r="15" fill="{dark}"/>'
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
    n = 10 if sp.leaf_shape == "lobed" else 12
    for i in range(n):
        a = i * 137.5  # golden angle keeps the spiral organic
        r = 4 + i * 1.8
        rad = math.radians(a)
        x, y = _C + r * math.cos(rad), _C + r * math.sin(rad)
        # leaves grow along the spiral but their tips stay inside the box
        size = min(0.8 + i * 0.05, (30 - r) / 9) * 13 / _LEAF_LEN.get(_resolve(sp.leaf_shape), 14)
        tone = 0.82 + i * 0.035
        out.append(
            _tleaf(
                sp,
                sp.leaf_shape,
                x,
                y,
                a + 90 + u(-25, 25),
                size * u(0.9, 1.1),
                _shade(sp.leaf_color, tone),
            )
        )
    return "".join(out)


def _canopy(sp: Species) -> str:
    """Mounded crown (trees, shrubs, veg bushes) seen from above, lit from
    the upper left: a shadowed underside, the crown's lobes, a few sunlit
    clumps on top and the rim leaves breaking its outline. No dark hole in
    the middle — a crown is highest, and lightest, at its center."""
    u = _rng(sp.key, "can")
    lite, deep = _shade(sp.leaf_color, 1.12), _shade(sp.leaf_color, 0.66)
    n_lobes = {"round": 6, "spread": 7, "airy": 4, "vase": 7, "clumps": 4, "umbrella": 9}.get(
        sp.crown, 6
    )
    squish = "scale(1.7 .34)" if sp.crown == "spread" else ""
    lobes = []
    for i in range(n_lobes):
        a = math.radians(i * 360 / n_lobes + u(-18, 18))
        if sp.crown == "airy":
            r, rr = u(11, 15), u(5, 7)
        elif sp.crown == "spread":
            r, rr = u(10, 14), u(11, 14)
        elif sp.crown == "vase":
            # pruned open-center (en vaso): foliage rides the scaffold limbs
            r, rr = u(15.5, 17), u(7.5, 9)
        elif sp.crown == "clumps":
            # olive: separate silvery clumps with ground between them
            r, rr = u(13, 15), u(8.5, 10)
        elif sp.crown == "umbrella":
            # flat parasol: many small scallops, a lacy rim
            r, rr = u(14, 16), u(8, 10)
        elif sp.crown == "weeping":
            # pepper tree: a small crown the hanging fronds spill out of
            r, rr = u(7, 9), u(8, 10)
        else:
            r, rr = u(11, 14), u(12, 15)
        lobes.append((_C + r * math.cos(a), _C + r * math.sin(a), rr))
    if sp.crown == "umbrella":
        lobes.append((_C, _C, 11))  # the parasol is closed in the middle

    def discs(pts, dx=0.0, dy=0.0, k=1.0):
        return "".join(
            f'<circle cx="{N(x + dx)}" cy="{N(y + dy)}" r="{N(rr * k)}"/>' for x, y, rr in pts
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
    if sp.crown == "weeping":
        # pepper tree: a fringe of long hanging fronds all around
        rim_shape, rim_n, rim_tip, rim_base = "drape", 7, 31, 10
    elif sp.leaf_shape == "lobed":
        # fig, plane: few big palmate leaves break the outline
        rim_n = 6
    rim = _ring(
        sp, rim_n, rim_base, _leaf_size(sp, rim_tip, rim_base), "rim", shape=rim_shape, tone=0.86
    )
    # sunlit clumps: the lobes facing the light, pulled up-left and smaller
    top = [(x, y, rr) for x, y, rr in lobes if (x - _C) + (y - _C) < 4]
    crown_top = (_C - 2.5, _C - 3, {"airy": 5, "spread": 8}.get(sp.crown, 8))
    # crown texture: small shadowed gaps between the leaf clumps
    gaps = []
    for i in range(5):
        a = math.radians(i * 72 + u(-12, 12))
        r = u(6, 15)
        gaps.append((_C + r * math.cos(a), _C + r * math.sin(a), u(1.1, 1.8)))
    lit = f'<g fill="{lite}">{discs(top, -1.8, -2.2, 0.62)}{discs([crown_top])}</g>'
    core = f'<g fill="{deep}" opacity=".55">{discs(gaps)}</g>'
    if sp.crown in ("vase", "clumps"):
        # the open middle shows the limbs: three or four scaffold branches
        # forking from the trunk under the foliage ring (vase), or the
        # twisted old wood between olive clumps
        d = ""
        for i in range(4 if sp.crown == "vase" else 3):
            a = math.radians(i * (90 if sp.crown == "vase" else 120) + 45 + u(-10, 10))
            ex, ey = _C + 15 * math.cos(a), _C + 15 * math.sin(a)
            bx, by = _C + 8 * math.cos(a + 0.35), _C + 8 * math.sin(a + 0.35)
            d += f"M{N(_C)} {N(_C)}Q{N(bx)} {N(by)} {N(ex)} {N(ey)}"
        core = (
            f'<path d="{d}" fill="none" stroke="#6A4129" stroke-width="2.2"'
            ' stroke-linecap="round"/>' + _disc(_C, _C, 2.4, "#8A5B3B")
        )
        lit = f'<g fill="{lite}">{discs(top, -1.4, -1.8, 0.5)}</g>'
        if sp.crown == "clumps":
            # olive leaves flash silver underneath in the wind
            silver = _shade(sp.leaf_color, 1.55)
            flecks = []
            for x, y, rr in lobes:
                for _k in range(3):
                    a = u(0, math.tau)
                    flecks.append((x + rr * 0.55 * math.cos(a), y + rr * 0.55 * math.sin(a), 1))
            lit += f'<g fill="{silver}">{discs(flecks)}</g>'
        body = (
            f'<g fill="{deep}">{discs(lobes, 1.6, 2.2)}</g>'
            + rim
            + f'<g fill="{sp.leaf_color}">{discs(lobes)}</g>'
            + lit
            + core
        )
    else:
        body = (
            f'<g fill="{deep}">{discs(lobes, 1.6, 2.2)}</g>'
            + f'<g fill="{sp.leaf_color}">{discs(lobes)}</g>'
            + rim
            + core
            + lit
        )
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


# --- demo-v4: own plan symbols for the crops that borrowed a drawer ---------


def _spoons(sp: Species) -> str:
    """Spinach: a tight rosette of dark, glossy spoon leaves on short
    stalks — broad blades with clear gaps, unlike lettuce's ruffled ball."""
    outer = _ring(sp, 5, 4, _leaf_size(sp, 30, 4, "spoon"), "sp1", shape="spoon", tone=0.86)
    inner = _ring(sp, 3, 2, _leaf_size(sp, 15, 2, "spoon"), "sp2", shape="spoon", a0=36, tone=1.18)
    return outer + inner


def _rocket(sp: Species) -> str:
    """Rocket: a loose, uneven rosette of deeply cut ladder-like leaves."""
    u = _rng(sp.key, "rkt")
    out = []
    for i in range(6):
        a = i * 60 + 30 + u(-14, 14)
        reach = u(24, 31)
        size = _leaf_size(sp, reach, 3, "runcinate")
        x, y = _C + 3 * math.cos(math.radians(a)), _C + 3 * math.sin(math.radians(a))
        tone = 0.88 if i % 2 else 1.08
        out.append(_tleaf(sp, "runcinate", x, y, a + 90, size, _shade(sp.leaf_color, tone)))
    return "".join(out)


def _radish(sp: Species) -> str:
    """Radish: a small upright fountain of rough leaves; at harvest the
    pink shoulder shows in the middle (see _accents)."""
    outer = _ring(sp, 6, 5, _leaf_size(sp, 26, 5, "ovate-serrate"), "rd", shape="ovate-serrate")
    inner = _ring(sp, 3, 3, _leaf_size(sp, 16, 3, "ovate-serrate"), "rd2", shape="ovate-serrate",
                  a0=60, tone=1.15)  # fmt: skip
    return outer + inner


def _beet(sp: Species) -> str:
    """Beet: broad glossy leaves on crimson stalks, the red veins radiating
    from the crown — the color tells it from every other root crop."""
    u = _rng(sp.key, "bt")
    leaves, veins = [], ""
    for i in range(7):
        a = i * 360 / 7 + u(-12, 12)
        reach = u(27, 31)
        rad = math.radians(a)
        leaves.append(
            _tleaf(
                sp,
                "chard",
                _C,
                _C,
                a + 90,
                _leaf_size(sp, reach, 0, "chard"),
                _shade(sp.leaf_color, 0.9 if i % 2 else 1.1),
            )  # fmt: skip
        )
        vx, vy = _C + reach * 0.86 * math.cos(rad), _C + reach * 0.86 * math.sin(rad)
        veins += f"M{N(_C)} {N(_C)}L{N(vx)} {N(vy)}"
    return "".join(leaves) + (
        f'<path d="{veins.replace(" -", "-")}" stroke="{sp.fruit_color}" stroke-width="1.3"'
        ' stroke-linecap="round"/>'
    )


def _peas(sp: Species) -> str:
    """Pea: a row climbing its netting — the string runs across the plot,
    paired round leaflets hug it and curly tendrils reach out."""
    u = _rng(sp.key, "pea")
    net = (
        '<path d="M5 40L59 24" stroke="#A8774F" stroke-width="1.2"/>'
        '<path d="M5 44L59 28" stroke="#A8774F" stroke-width=".6" stroke-dasharray="1.5 2"/>'
    )
    out = []
    curls = ""
    for i in range(7):
        t = (i + 0.5) / 7
        x, y = 5 + 54 * t, 40 - 16 * t
        side = 1 if i % 2 else -1
        ang = -16 + (0 if side > 0 else 180) + u(-20, 20)
        tone = 0.88 if i % 2 else 1.08
        out.append(_tleaf(sp, "pair", x, y, ang, u(2.1, 2.6), _shade(sp.leaf_color, tone)))
        cx, cy = x + side * 9 * 0.27, y + side * 9
        curls += f"M{N(x)} {N(y)}Q{N(cx + 4)} {N(cy)} {N(cx)} {N(cy + side * 3)}q-2-1-1-3"
    return (
        net
        + "".join(out)
        + (
            f'<path d="{curls.replace(" -", "-")}" fill="none"'
            f' stroke="{_shade(sp.leaf_color, 0.8)}" stroke-width=".8"/>'
        )
    )


def _cucumber(sp: Species) -> str:
    """Cucumber: two runners crossing the plot with pointed heart leaves
    along them and tendrils at the tips (the squashes fan out from one
    point instead)."""
    u = _rng(sp.key, "cuc")
    stem = _shade(sp.leaf_color, 0.7)
    runs = (
        "M32 34Q20 24 6 30",
        "M32 34Q44 44 58 36",
    )
    out = [
        f'<path d="{"".join(runs)}M6 30q-3-3 0-5M58 36q3 3 0 5" fill="none" stroke="{stem}"'
        ' stroke-width="1.3"/>'
    ]
    spots = (
        (22, 27, -120),
        (12, 29, -70),
        (40, 40, 60),
        (51, 38, 110),
        (30, 33, 10),
        (33, 36, 190),
    )
    for i, (x, y, a) in enumerate(spots):
        tone = 0.86 if i % 2 else 1.08
        out.append(
            _tleaf(sp, "heart", x, y, a + u(-10, 10), u(1.2, 1.45), _shade(sp.leaf_color, tone))
        )
    return "".join(out)


def _staked(sp: Species) -> str:
    """Tomato: compound leaves reaching out from its stake in two tiers —
    long ones underneath, shorter lit ones on top — an open star, never the
    round mound of a pepper."""
    outer = _ring(sp, 5, 4, (31 - 4) / 21, "tm1", shape="compound", tone=0.84)
    inner = _ring(sp, 3, 3, (19 - 3) / 21, "tm2", shape="compound", a0=36, tone=1.12)
    stake = (
        f'<circle cx="{N(_C)}" cy="{N(_C)}" r="2.2" fill="#A8774F"'
        ' stroke="#6A4129" stroke-width=".6"/>'
    )
    return outer + inner + stake


def _bush_squash(sp: Species) -> str:
    """Zapallito de tronco: a bush, not a runner — broad leaves on visible
    stalks all around one crown, with the fruit sitting next to it."""
    stalk = "".join(
        f"M{N(_C)} {N(_C)}L{N(_C + 15 * math.cos(a))} {N(_C + 15 * math.sin(a))}"
        for a in (math.radians(k * 72 - 90) for k in range(5))
    )
    return (
        f'<path d="{stalk}" fill="none" stroke="{_shade(sp.leaf_color, 1.35)}" stroke-width="1.6"/>'
        + _ring(sp, 5, 14, 0.98, "bs1", shape="squash", a0=54, tone=0.88)
        + _ring(sp, 5, 4, 0.66, "bs2", shape="squash", a0=36, tone=1.14)
    )


def _bush_squash_accents(sp: Species, stage: str) -> str:
    """Flowers open between the leaves; the round fruits grow
    against the crown, never loose on the soil."""
    if stage != "fruto":
        return _default_accents(sp, stage)
    rim, lit = _shade(sp.fruit_color, 0.5), _shade(sp.fruit_color, 1.65)
    out = ""
    for deg in (20, 140, 260):
        a = math.radians(deg)
        x, y = _C + 7 * math.cos(a), _C + 7 * math.sin(a)
        out += (
            f'<circle cx="{N(x)}" cy="{N(y)}" r="4.7" fill="{_shade(sp.fruit_color, 1.25)}"'
            f' stroke="{rim}" stroke-width=".7"/>'
            f'<circle cx="{N(x - 1.6)}" cy="{N(y - 1.8)}" r="1.4" fill="{lit}"/>'
            f'<circle cx="{N(x + 0.6)}" cy="{N(y + 0.6)}" r=".9" fill="{rim}"/>'
        )
    return out


def _potato(sp: Species) -> str:
    """Potato: compound leaves arching out of the hill, younger ones on top."""
    return (
        _disc(_C, _C, 13, _shade(sp.leaf_color, 0.62))
        + _ring(sp, 7, 8, 1.2, "po1", shape="potato", tone=0.86)
        + _ring(sp, 5, 5, 0.95, "po2", shape="ovate", a0=26, tone=0.98)
        + _ring(sp, 4, 0, 0.72, "po3", shape="ovate", tone=1.14)
    )


def _potato_accents(sp: Species, stage: str) -> str:
    """Small tubers showing at the edge of the hill at harvest."""
    if stage != "fruto":
        return _default_accents(sp, stage)
    rim = _shade(sp.fruit_color, 0.6)
    out = ""
    for deg, r in ((35, 20), (62, 23), (170, 21), (290, 22)):
        a = math.radians(deg)
        x, y = _C + r * math.cos(a), _C + r * math.sin(a)
        out += (
            f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="4.2" ry="3" fill="{sp.fruit_color}"'
            f' stroke="{rim}" stroke-width=".6" transform="rotate({deg + 70} {N(x)} {N(y)})"/>'
        )
    return out


def _corn(sp: Species) -> str:
    """Maize from above: two ranks of long ribbon blades (corn leaves
    alternate on opposite sides of the stalk, so from above they make a
    loose two-winged spray, not an even star), each curving as it arches
    over, with a pale midrib, around the stalk."""
    u = _rng(sp.key, "corn")
    under, over, ribs = "", "", ""
    axis = 28.0
    for i, off in enumerate((-40, 146, -12, 172, 16, 202, 44, 228, 100, 280)):
        a = math.radians(axis + off + u(-4, 4))
        ln = u(26, 30) if i < 8 else u(17, 20)  # two short upper blades across
        bend = 9 * (1 if i % 2 else -1)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (_C + 2 * ca, _C + 2 * sa)
        p1 = (_C + ln * 0.35 * ca, _C + ln * 0.35 * sa)
        p2 = (_C + ln * 0.7 * ca - bend * 0.5 * sa, _C + ln * 0.7 * sa + bend * 0.5 * ca)
        p3 = (_C + ln * ca - bend * sa, _C + ln * sa + bend * ca)
        d, pts = blade(p0, p1, p2, p3, 6.2, n=6)
        if i % 3 == 2:
            under += d
        else:
            over += d
        ribs += f"M{N(pts[1][0])} {N(pts[1][1])}" + "".join(f"L{N(x)} {N(y)}" for x, y in pts[2:-1])
    edge = _edge(sp.leaf_color)
    return (
        f'<path d="{under}" fill="{_shade(sp.leaf_color, 0.8)}" stroke="{edge}" stroke-width=".5"/>'
        f'<path d="{over}" fill="{sp.leaf_color}" stroke="{edge}" stroke-width=".5"/>'
        f'<path d="{ribs}" fill="none" stroke="{_shade(sp.leaf_color, 1.3)}" stroke-width=".6"/>'
        + _disc(_C, _C, 3, _shade(sp.leaf_color, 0.62))
    )


def _corn_accents(sp: Species, stage: str) -> str:
    """The tassel is what the eye finds on a corn plant from above: a
    straw starburst over the stalk while flowering, drying to tan by
    harvest, when two husked ears lie along the stalk."""
    if stage not in ("flor", "fruto"):
        return ""
    straw = sp.flower_color if stage == "flor" else _shade(sp.flower_color, 0.82)
    u = _rng(sp.key, "tassel")
    d = "".join(
        f"M{N(_C)} {N(_C)}L{N(_C + r * math.cos(a))} {N(_C + r * math.sin(a))}"
        for a, r in ((math.radians(k * 51 + u(-8, 8)), u(6, 8.5)) for k in range(7))
    )
    out = (
        f'<path d="{d}" fill="none" stroke="{straw}" stroke-width="1.3" stroke-linecap="round"/>'
        f'<circle cx="{N(_C)}" cy="{N(_C)}" r="2" fill="{straw}"/>'
    )
    if stage == "fruto":
        ears = ""
        for a in (math.radians(28 - 70), math.radians(28 + 110)):
            x, y = _C + 11 * math.cos(a), _C + 11 * math.sin(a)
            rot = N(math.degrees(a))
            ears += (
                f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="6.4" ry="2.6" fill="#9DBE6A"'
                f' stroke="#5F7A3A" stroke-width=".5" transform="rotate({rot} {N(x)} {N(y)})"/>'
                f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="4.4" ry="1.2" fill="{sp.fruit_color}"'
                f' transform="rotate({rot} {N(x)} {N(y)})"/>'
            )
        out = ears + out
    return out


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
    "solanum-lycopersicum": "staked",
    "spinacia-oleracea": "spoons",
    "eruca-vesicaria": "rocket",
    "raphanus-sativus": "radish",
    "beta-vulgaris": "beet",
    "pisum-sativum": "peas",
    "cucumis-sativus": "cucumber",
    "zea-mays": "corn",
    "cucurbita-pepo": "bush-squash",
    "solanum-tuberosum": "potato",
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
    "staked": _staked,
    "spoons": _spoons,
    "rocket": _rocket,
    "radish": _radish,
    "beet": _beet,
    "peas": _peas,
    "cucumber": _cucumber,
    "corn": _corn,
    "bush-squash": _bush_squash,
    "potato": _potato,
    "spikes": lambda sp: (
        _ring(sp, 6, 4, 1.85, "spk", shape="lanceolate")
        + _disc(_C, _C, 3, _shade(sp.leaf_color, 0.7))
    ),
}


_ACCENTS_BY_KEY = {
    "zea-mays": _corn_accents,
    "cucurbita-pepo": _bush_squash_accents,
    "solanum-tuberosum": _potato_accents,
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
    return _merge(_DRAWERS[_kind(sp)](sp) + _accents(sp, stage))


@cache
def top_marker_parts(species_key: str) -> dict:
    """Marker split for the sandbox payload: canopy body plus one accent
    fragment per growth stage, so the client can swap the accent without
    shipping four full markers per species."""
    sp = get_species(species_key)
    body = _merge(_DRAWERS[_kind(sp)](sp))
    return {
        "base": body,
        "acc": {stage: _accents(sp, stage) for stage in STAGES},
    }
