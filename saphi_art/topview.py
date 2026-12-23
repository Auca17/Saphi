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
    """Leaf outline: a breath darker than the leaf, so overlapping leaves
    read as soft layers. Never an ink line: it turned every plant spiky."""
    return _shade(color, 0.8)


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
        return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{N(round(s * 7) / 5)}"/>'
    return f'<path d="{d}" fill="{c}" stroke="{_edge(c)}" stroke-width=".4"/>'


# top-view-only outlines: a clover for trifoliate leaves; a spoon on its
# stalk (spinach); a deeply cut, ladder-like leaf (rocket); a broad leaf
# with a long stalk (beet); a heart with pointed lobes (cucumber); a pair
# of round leaflets (pea)
_TOP_PATHS = {
    # rounded takes on the side-view leaves: from above, at 40 px, a toothed
    # or hair-thin outline reads as noise
    "needle": "M-1.5 0C-2.3-5-1.7-11 0-14C1.7-11 2.3-5 1.5 0Z",
    "linear": "M-1.5 0C-2.1-7-1.4-13 0-17C1.4-13 2.1-7 1.5 0Z",
    "strap": "M-2.2 0C-3.2-9-2.6-18 0-23C2.6-18 3.2-9 2.2 0Z",
    "lanceolate": "M0 0C-3.4-2.4-4.6-8.4 0-14C4.6-8.4 3.4-2.4 0 0Z",
    "ovate-serrate": "M0 0C-3.6-.8-6-3.4-5.2-7C-4.6-10.4-2-13 0-14"
    "C2-13 4.6-10.4 5.2-7C6-3.4 3.6-.8 0 0Z",
    "lobed": "M0 0C-3-.4-7-1.6-7.4-4C-7.6-5.8-5.8-6.2-4.8-6.4C-7-8-7.4-10.6-6-11.4"
    "C-4.6-12-3.4-10.8-2.6-10"
    "C-2.6-12.6-1.4-15 0-15C1.4-15 2.6-12.6 2.6-10C3.4-10.8 4.6-12 6-11.4C7.4-10.6 7-8 4.8-6.4"
    "C5.8-6.2 7.6-5.8 7.4-4C7-1.6 3-.4 0 0Z",
    "trifoliate": "M0 0Q-6-2-5.4-5.6Q-3.6-8-1-6Q-1.6-9.6 0-9.6Q1.6-9.6 1-6Q3.6-8 5.4-5.6Q6-2 0 0Z",
    "spoon": "M-.6 0L-.7-5Q-5-6-4.6-10.6Q-3.6-14.6 0-14.6Q3.6-14.6 4.6-10.6Q5-6 .7-5L.6 0Z",
    "runcinate": "M-.8 0L-1-2.4Q-4.4-2-3.6-3.8L-1.6-5.4Q-5.4-5.4-4.4-7.2L-2.2-8.8Q-5-15.6 0-16"
    "Q5-15.6 2.2-8.8L4.4-7.2Q5.4-5.4 1.6-5.4L3.6-3.8Q4.4-2 1-2.4L.8 0Z",
    "chard": "M-.7 0L-.8-6Q-5.4-7-5.4-12Q-4.8-17 0-17.6Q4.8-17 5.4-12Q5.4-7 .8-6L.7 0Z",
    "heart": "M0 0C-2-1.6-7-2-7.4-5.6C-7.6-8.4-5-9.6-3.8-10C-2.6-12-1.4-13.4 0-14"
    "C1.4-13.4 2.6-12 3.8-10C5-9.6 7.6-8.4 7.4-5.6C7-2 2-1.6 0 0Z",
    "pair": "M0 0Q-4.6-.6-5-3.6Q-4.6-6.6-1.4-5.4L-.4-2.6ZM0 0Q4.6-.6 5-3.6Q4.6-6.6 1.4-5.4L.4-2.6Z",
    # a broad squash leaf with five round lobes; a potato leaf: a big end
    # leaflet over a pair of smaller ones
    "squash": "M0 0Q-9-.6-7.6-4.6-5.8-6 -8.8-8-7-12.6-4.4-11.4-3-15.4 0-15"
    "Q3-15.4 4.4-11.4 7-12.6 8.8-8"
    " 5.8-6 7.6-4.6 9-.6 0 0Z",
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
        "compound": 21,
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


def _under(sp: Species, rad: float, tone: float = 0.66) -> str:
    """The plant's own shade: a soft body under the leaves, so the gaps
    between them read as depth and not as bare soil."""
    return f'<circle cx="{N(_C)}" cy="{N(_C)}" r="{N(rad)}" fill="{_shade(sp.leaf_color, tone)}"/>'


def _tiers(sp: Species, shape: str, rings, under: float = 0.0, core: float = 0.0) -> str:
    """A plant as a gardener sees it from above: rings of leaves, the low
    ones in shade and the top ones in light. ``rings`` is (leaves, base
    radius, tip radius, tone), outermost first."""
    out = _under(sp, under) if under else ""
    for i, (n, base_r, tip_r, tone) in enumerate(rings):
        out += _ring(
            sp,
            n,
            base_r,
            _leaf_size(sp, tip_r, base_r, shape),
            f"tier{i}",
            shape=shape,
            a0=i * 180 / n,
            tone=tone,
        )
    return out + (_disc(_C, _C, core, _shade(sp.leaf_color, 1.25)) if core else "")


def _dome(sp: Species, shape: str, n: int, size: float, reach: float, under: float) -> str:
    """A low dome of many leaves in sunflower order, drawn from the rim in:
    dark at the edge, lit on top (mint, parsley, vines on their support)."""
    u = _rng(sp.key, "dome")
    out = [_under(sp, under)]
    for i in reversed(range(n)):
        t = math.sqrt((i + 0.5) / n)
        a = i * 137.508
        x = _C + reach * t * math.cos(math.radians(a))
        y = _C + reach * t * math.sin(math.radians(a))
        tone = (1.16, 1.0, 0.84)[min(2, int(t * 3))]
        out.append(
            _tleaf(
                sp,
                shape,
                x,
                y,
                a + 90 + u(-22, 22),
                size * u(0.9, 1.1),
                _shade(sp.leaf_color, tone),
            )
        )
    return "".join(out)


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

# habits whose flower spikes stand clear of the leaves
_SPIKY = {"aromatic", "perennial", "shrub", "bulb-strap"}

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
    n_spots = 9 if stage == "flor" and sp.key in _COVER_BLOOM else 5
    if stage == "flor" and sp.flower_shape == "spike" and sp.archetype in _SPIKY:
        # flower spikes stand all around the plant and lean outward
        body = ""
        for i in range(9):
            deg = i * 40 + u(-9, 9)
            a = math.radians(deg)
            x, y = _C + 21 * math.cos(a), _C + 21 * math.sin(a)
            body += (
                f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="5.6" ry="1.9"'
                f' transform="rotate({N(deg)} {N(x)} {N(y)})"/>'
            )
        return f'<g fill="{color}" stroke="{_shade(color, 0.75)}" stroke-width=".5">{body}</g>'
    for i in range(n_spots):
        a = math.radians(i * 360 / n_spots + u(-28, 28))
        rr = u(11, 17) if n_spots == 5 else u(5, 20)
        spots.append((_C + rr * math.cos(a), _C + rr * math.sin(a), u(2.8, 3.5)))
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
    """Flat rosette seen from above: ruffled lettuce, strawberry trefoils."""
    if sp.leaf_shape == "trifoliate":
        return _tiers(
            sp, "trifoliate", ((9, 11, 31, 0.8), (7, 6, 22, 1.0), (4, 1, 12, 1.16)), under=17
        )
    return _tiers(
        sp,
        "round",
        ((9, 8, 31, 0.84), (7, 4, 23, 0.98), (5, 1, 15, 1.16), (3, 0, 8, 1.34)),
        under=20,
    )


def _cushion(sp: Species) -> str:
    """Low dense mound of fine leaves (lavender)."""
    return _tiers(sp, "needle", ((20, 12, 29, 0.76), (15, 6, 23, 0.96), (9, 1, 15, 1.16)), under=19)


def _spray(sp: Species) -> str:
    """Upright woody spray (rosemary): long stiff sprigs, a few of them
    reaching past the rest."""
    return _tiers(sp, "needle", ((11, 7, 31, 0.8), (11, 5, 24, 1.05), (6, 1, 15, 1.3)), under=12)


def _mat(sp: Species) -> str:
    """Creeping ground cover (mint): a rug of many small leaf pairs."""
    return _dome(sp, sp.leaf_shape, 24, 0.66, 21, 22)


def _fan(sp: Species) -> str:
    """Blades or straps arching from a basal point (grasses, alliums)."""
    if sp.leaf_shape == "linear":  # a tussock of fine blades
        return _tiers(sp, "linear", ((21, 4, 31, 0.8), (15, 3, 25, 1.0), (9, 1, 17, 1.22)), under=9)
    if sp.key == "allium-schoenoprasum":
        return _tiers(sp, "needle", ((17, 5, 30, 0.8), (13, 3, 22, 1.0), (8, 0, 13, 1.2)), under=11)
    if sp.key.startswith("allium"):
        return _tiers(sp, "strap", ((7, 2, 31, 0.86), (5, 1, 23, 1.14)), under=5)
    return _tiers(sp, "strap", ((11, 3, 31, 0.8), (8, 2, 25, 1.0), (5, 0, 16, 1.22)), under=9)


def _fronds(sp: Species) -> str:
    """Open fountain of fine fronds (carrot top)."""
    return _tiers(sp, "feathery", ((8, 5, 31, 0.86), (6, 3, 24, 1.08), (3, 0, 14, 1.3)), under=12)


def _tuft(sp: Species) -> str:
    """Leafy tuft in tiers (sage, basil, fennel, oregano)."""
    if sp.leaf_shape == "feathery":
        return _tiers(sp, "feathery", ((10, 6, 31, 0.8), (7, 2, 22, 1.1)), under=11)
    if sp.leaf_shape == "round":
        return _dome(sp, "round", 20, 0.62, 21, 20)
    if sp.leaf_shape in ("needle", "linear", "lanceolate"):
        return _tiers(
            sp, "lanceolate", ((10, 9, 31, 0.8), (8, 4, 23, 1.0), (5, 0, 13, 1.2)), under=14
        )
    return _tiers(sp, "ovate", ((7, 8, 31, 0.82), (5, 4, 23, 1.02), (4, 0, 13, 1.22)), under=16)


def _sprawl(sp: Species) -> str:
    """Low spreading plant of cut leaves (verbena, parsley)."""
    if sp.key == "petroselinum-crispum":
        return _dome(sp, "lobed", 13, 0.95, 18, 17)
    return _dome(sp, "ovate", 28, 0.6, 21, 21)


def _vine(sp: Species) -> str:
    """A climber over its support: overlapping leaves with a few tendrils
    reaching past them."""
    u = _rng(sp.key, "vine")
    d = ""
    for i in range(4):
        a = math.radians(i * 90 + u(10, 60))
        x, y = _C + 20 * math.cos(a), _C + 20 * math.sin(a)
        ex, ey = _C + 30 * math.cos(a + 0.2), _C + 30 * math.sin(a + 0.2)
        d += f"M{N(x)} {N(y)}Q{N(ex)} {N(y)} {N(ex)} {N(ey)}"
    curls = (
        f'<path d="{d}" fill="none" stroke="{_shade(sp.leaf_color, 1.15)}" stroke-width="1"'
        ' stroke-linecap="round"/>'
    )
    if sp.leaf_shape == "trifoliate":
        return curls + _dome(sp, "trifoliate", 15, 1.3, 19, 16)
    if sp.key == "vitis-vinifera":  # fewer, broader leaves than the passionflower
        return curls + _dome(sp, "squash", 11, 0.98, 18, 17)
    return curls + _dome(sp, "lobed", 12, 1.0, 18.5, 14)


def _canopy(sp: Species) -> str:
    """Mounded crown (trees, shrubs, veg bushes) seen from above, lit from
    the upper left: a shadowed underside, the crown's lobes, a few sunlit
    clumps on top and the rim leaves breaking its outline. No dark hole in
    the middle — a crown is highest, and lightest, at its center."""
    u = _rng(sp.key, "can")
    lite, deep = _shade(sp.leaf_color, 1.12), _shade(sp.leaf_color, 0.66)
    n_lobes = {"round": 6, "spread": 7, "airy": 6, "vase": 7, "clumps": 4, "umbrella": 9}.get(
        sp.crown, 6
    )
    lobes = []
    for i in range(n_lobes):
        a = math.radians(i * 360 / n_lobes + u(-18, 18))
        if sp.crown == "airy":
            r, rr = u(12, 15), u(6, 8)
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
    rim_n, rim_tip, rim_base = (9 if sp.leaf_shape == "pinnate" else 12, 30, 15)
    if sp.crown == "weeping":
        # pepper tree: a fringe of long hanging fronds all around
        rim_shape, rim_n, rim_tip, rim_base = "drape", 10, 31, 9
    elif sp.leaf_shape == "lobed":
        # fig, plane: few big palmate leaves break the outline
        rim_n = 7
    rim = _ring(
        sp, rim_n, rim_base, _leaf_size(sp, rim_tip, rim_base), "rim", shape=rim_shape, tone=0.8
    )
    # sunlit clumps: the lobes facing the light, pulled up-left and smaller
    top = [(x, y, rr) for x, y, rr in lobes if (x - _C) + (y - _C) < 4]
    crown_top = (_C - 2.5, _C - 3, {"airy": 5, "spread": 8}.get(sp.crown, 8))
    lit = f'<g fill="{lite}">{discs(top, -1.8, -2.2, 0.62)}{discs([crown_top])}</g>'
    core = ""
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
        # leaves catching the light on top of the crown: its texture
        top_shape = "ovate" if rim_shape in ("feathery", "drape") else rim_shape
        leaves = _ring(
            sp,
            3 if rim_shape == "lobed" else 6,
            7,
            8 / _LEAF_LEN[top_shape],
            "top",
            shape=top_shape,
            tone=1.04,
        )
        body = (
            f'<g fill="{deep}">{discs(lobes, 1.2, 1.6)}</g>'
            + rim
            + f'<g fill="{sp.leaf_color}">{discs(lobes)}</g>'
            + lit
            + leaves
        )
    return body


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
    """Opuntia from above: fleshy pads fanning out from the base, each with
    its lit side and a few spines."""
    u = _rng(sp.key, "pads")
    under, over, spines = "", "", ""
    for i in range(8):
        a = i * 45 + u(-9, 9)
        rad = u(15, 18)
        x, y = _C + rad * math.cos(math.radians(a)), _C + rad * math.sin(math.radians(a))
        turn = f' transform="rotate({N(a)} {N(x)} {N(y)})"/>'
        under += f'<ellipse cx="{N(x)}" cy="{N(y)}" rx="13" ry="6.4"{turn}'
        over += f'<ellipse cx="{N(x)}" cy="{N(y - 0.6)}" rx="11" ry="4.6"{turn}'
        spines += "".join(
            f'<circle cx="{N(x + k * math.cos(math.radians(a)))}"'
            f' cy="{N(y + k * math.sin(math.radians(a)))}" r=".7"/>'
            for k in (-5, 1, 7)
        )
    return (
        f'<g fill="{_shade(sp.leaf_color, 0.72)}">{under}</g><g fill="{sp.leaf_color}">{over}</g>'
        f'<g fill="{_shade(sp.leaf_color, 1.6)}">{spines}</g>'
        + _disc(_C, _C, 5, _shade(sp.leaf_color, 1.14))
    )


def _vase(sp: Species) -> str:
    """Jarilla: an open bush of tiny resinous leaflets on thin stems."""
    u = _rng(sp.key, "vase")
    return _spokes(9, 3, 28, _shade(sp.leaf_color, 0.6), 1.1, u) + _felt(sp, 46, 2.5, 27)


def _broom(sp: Species) -> str:
    """Retamo: a dense spray of bright rods seen end-on from the center."""
    u = _rng(sp.key, "broom")
    return (
        _under(sp, 13)
        + _spokes(26, 5, 31, _shade(sp.leaf_color, 0.78), 1.7, u, 7)
        + _spokes(20, 3, 25, sp.leaf_color, 1.7, u)
        + _spokes(12, 0, 15, _shade(sp.leaf_color, 1.25), 1.6, u, 11)
    )


def _bigleaf(sp: Species) -> str:
    """Eggplant: few, very large leaves."""
    return _tiers(sp, "ovate", ((5, 6, 31, 0.82), (4, 2, 22, 1.04), (2, 0, 11, 1.25)), under=11)


def _runner(sp: Species) -> str:
    """Winter squash: a runner crossing the plot with broad leaves on both
    sides of it."""
    stem = (
        f'<path d="M4 {N(_C + 10)}Q{N(_C)} {N(_C - 12)} 60 {N(_C + 4)}"'
        f' stroke="{_shade(sp.leaf_color, 0.7)}" stroke-width="2" fill="none"/>'
    )
    spots = ((14, 34, -40, 0.84), (20, 30, 175, 0.84), (34, 28, -8, 0.92), (46, 29, 165, 0.84),
             (47, 31, 40, 1.0), (24, 32, 5, 1.1), (38, 28, 190, 1.14))  # fmt: skip
    return stem + "".join(
        _tleaf(sp, "squash", x, y, a, 1.32, _shade(sp.leaf_color, tone)) for x, y, a, tone in spots
    )


def _felt(sp: Species, n: int, r: float, reach: float) -> str:
    """Tiny leaves in sunflower order, dark at the rim and lit on top."""
    groups: dict[float, str] = {0.82: "", 1.0: "", 1.2: ""}
    for i in reversed(range(n)):
        t = math.sqrt((i + 0.5) / n)
        a = i * 2.39996
        tone = (1.2, 1.0, 0.82)[min(2, int(t * 3))]
        groups[tone] += (
            f'<circle cx="{N(_C + reach * t * math.cos(a))}"'
            f' cy="{N(_C + reach * t * math.sin(a))}" r="{N(r)}"/>'
        )
    return "".join(f'<g fill="{_shade(sp.leaf_color, k)}">{v}</g>' for k, v in groups.items())


def _dotmat(sp: Species) -> str:
    """Thyme: a fine felt of tiny leaves hugging the ground."""
    return _under(sp, 26, 0.72) + _felt(sp, 52, 2.5, 27)


def _sprigs(sp: Species) -> str:
    """Salvia nativa: a loose silvery dome of small leaves."""
    return _dome(sp, "lanceolate", 28, 0.78, 20, 18)


# --- demo-v4: own plan symbols for the crops that borrowed a drawer ---------


def _spoons(sp: Species) -> str:
    """Spinach: a rosette of dark, glossy spoon leaves."""
    return _tiers(sp, "spoon", ((8, 4, 31, 0.86), (6, 2, 22, 1.12), (3, 0, 12, 1.3)), under=9)


def _rocket(sp: Species) -> str:
    """Rocket: a loose rosette of deeply cut leaves."""
    return _tiers(sp, "runcinate", ((8, 4, 31, 0.82), (6, 2, 23, 1.06), (3, 0, 13, 1.25)), under=8)


def _radish(sp: Species) -> str:
    """Radish: a small fountain of rough leaves; at harvest the pink
    shoulder shows in the middle (see _accents)."""
    return _tiers(
        sp, "ovate-serrate", ((7, 9, 30, 0.84), (5, 4, 21, 1.04), (3, 1, 13, 1.22)), under=11
    )


def _beet(sp: Species) -> str:
    """Beet: broad glossy leaves on crimson stalks, the red veins radiating
    from the crown — the color tells it from every other root crop."""
    u = _rng(sp.key, "bt")
    leaves, veins = [], ""
    for i in range(9):
        a = i * 40 + u(-8, 8)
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
    return (
        _under(sp, 12)
        + "".join(leaves)
        + (
            f'<path d="{veins.replace(" -", "-")}" stroke="{sp.fruit_color}" stroke-width="1.3"'
            ' stroke-linecap="round"/>'
        )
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
    for i in range(9):
        t = (i + 0.5) / 9
        x, y = 9 + 46 * t, 40 - 16 * t
        side = 1 if i % 2 else -1
        ang = -16 + (0 if side > 0 else 180) + u(-20, 20)
        tone = 0.88 if i % 2 else 1.08
        out.append(_tleaf(sp, "pair", x, y, ang, u(2.5, 3), _shade(sp.leaf_color, tone)))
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
        (15, 30, -30),
        (17, 30, 190),
        (47, 38, 10),
        (46, 37, 160),
        (24, 28, 185),
        (40, 38, 5),
        (28, 31, 5),
        (36, 35, 185),
    )
    for i, (x, y, a) in enumerate(spots):
        tone = 0.86 if i % 2 else 1.08
        out.append(
            _tleaf(sp, "heart", x, y, a + u(-10, 10), u(1.4, 1.6), _shade(sp.leaf_color, tone))
        )
    return "".join(out)


def _staked(sp: Species) -> str:
    """Tomato: compound leaves reaching out from its stake in tiers — an
    open star, never the round mound of a pepper."""
    stake = (
        f'<circle cx="{N(_C)}" cy="{N(_C)}" r="2.2" fill="#A8774F"'
        ' stroke="#6A4129" stroke-width=".6"/>'
    )
    return _tiers(sp, "compound", ((7, 4, 30, 0.8), (5, 3, 21, 1.06)), under=11) + stake


def _bush_squash(sp: Species) -> str:
    """Zapallito de tronco: a bush, not a runner — broad leaves on visible
    stalks all around one crown, with the fruit sitting next to it."""
    stalk = "".join(
        f"M{N(_C)} {N(_C)}L{N(_C + 15 * math.cos(a))} {N(_C + 15 * math.sin(a))}"
        for a in (math.radians(k * 72 - 90) for k in range(5))
    )
    return (
        f'<path d="{stalk}" fill="none" stroke="{_shade(sp.leaf_color, 1.35)}" stroke-width="1.6"/>'
        + _under(sp, 14)
        + _ring(sp, 6, 12, 1.2, "bs1", shape="squash", a0=54, tone=0.86)
        + _ring(sp, 5, 5, 0.86, "bs2", shape="squash", a0=36, tone=1.12)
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
        _under(sp, 16)
        + _ring(sp, 8, 8, 1.25, "po1", shape="potato", tone=0.84)
        + _ring(sp, 6, 5, 1.0, "po2", shape="ovate", a0=26, tone=0.98)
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
# --- Nursery ornamentals ---------------------------------------------------


def _bigbush(sp: Species) -> str:
    """Hibiscus: broad toothed leaves in loose tiers."""
    return _tiers(
        sp, "ovate-serrate", ((8, 11, 31, 0.78), (6, 6, 23, 1.0), (4, 1, 13, 1.2)), under=17
    )


def _doubled(sp: Species, shape: str, rings, edge: str, inner: str, under: float) -> str:
    """Two-colour leaves: the full leaf in ``edge`` and a smaller one on
    top in ``inner`` (variegated euonymus, marbled cyclamen)."""
    out = _under(sp, under)
    u = _rng(sp.key, "double")
    for i, (n, base_r, tip_r, tone) in enumerate(rings):
        size = _leaf_size(sp, tip_r, base_r, shape)
        angles = [i * 180 / n + j * 360 / n + u(-9, 9) for j in range(n)]
        for color, r0, s in ((edge, base_r, 1.0), (inner, base_r + size * 2.2, 0.66)):
            for a in angles:
                rad = math.radians(a)
                x, y = _C + r0 * math.cos(rad), _C + r0 * math.sin(rad)
                out += _tleaf(sp, shape, x, y, a + 90, size * s, _shade(color, tone))
    return out


def _edged(sp: Species) -> str:
    """Euonymus: green leaves with a wide golden edge."""
    rings = ((10, 15, 30, 0.86), (8, 7, 22, 1.0), (4, 0, 12, 1.1))
    return _doubled(sp, "ovate", rings, sp.flower_color, sp.leaf_color, 19)


def _marbled(sp: Species) -> str:
    """Cyclamen: a rosette of round leaves with a silver heart."""
    rings = ((7, 9, 31, 0.9), (4, 2, 18, 1.1))
    return _doubled(sp, "round", rings, sp.leaf_color, "#A9C7AE", 12)


def _ball(sp: Species) -> str:
    """Clipped box: a smooth lit sphere stippled with tiny leaves."""
    base = sp.leaf_color
    out = _disc(_C, _C, 29, _shade(base, 0.62)) + _disc(_C - 1.5, _C - 2, 26.4, _shade(base, 0.84))
    out += _disc(_C - 4, _C - 5, 20, base) + _disc(_C - 7, _C - 8, 11, _shade(base, 1.14))
    dots = ""
    for i in range(46):
        r, a = 28 * math.sqrt((i + 0.5) / 46), math.radians(i * 137.508)
        dots += f"M{N(_C + r * math.cos(a))} {N(_C + r * math.sin(a))}h.1"
    return out + (
        f'<path d="{dots}" fill="none" stroke="{_shade(base, 1.3)}" stroke-width="2.2"'
        ' stroke-linecap="round" opacity=".7"/>'
    )


def _rosebush(sp: Species) -> str:
    """Rose: few open canes, small leaflets, ground showing between."""
    canes = _spokes(5, 2, 23, "#6E7A45", 1.8, _rng(sp.key, "cane"))
    return canes + _dome(sp, "trifoliate", 15, 1.35, 22, 7)


def _arching(sp: Species) -> str:
    """Firethorn: long branches arching out, small leaves along each."""
    u = _rng(sp.key, "arch")
    d, tiers = "", ["", "", ""]
    for i in range(7):
        a = i * 360 / 7 + u(-10, 10)
        pts = []
        for t in (9, 17, 25):
            rad = math.radians(a + t * 1.1)
            pts.append((_C + t * math.cos(rad), _C + t * math.sin(rad)))
        d += f"M{N(_C)} {N(_C)}Q{N(pts[0][0])} {N(pts[0][1])} {N(pts[2][0])} {N(pts[2][1])}"
        for k, (x, y) in enumerate(pts):
            for s in (-46, 40):
                tiers[k] += _tleaf(
                    sp,
                    "ovate",
                    x,
                    y,
                    a + 115 + s,
                    0.62,
                    _shade(sp.leaf_color, (1.18, 1.0, 0.84)[k]),
                )
    stems = (
        f'<path d="{d}" fill="none" stroke="#6A4129" stroke-width="1.6" stroke-linecap="round"/>'
    )
    return _under(sp, 9) + stems + "".join(reversed(tiers))


def _hedge(sp: Species) -> str:
    """Golden privet: a square-shouldered clump, as it is grown."""
    u = _rng(sp.key, "hedge")
    out = f'<rect x="8" y="8" width="48" height="48" rx="13" fill="{_shade(sp.leaf_color, 0.62)}"/>'
    for tone, step, size in ((0.86, 10.5, 0.86), (1.08, 10.5, 0.72)):
        off = 0 if tone < 1 else step / 2
        for i in range(5 if tone < 1 else 4):
            for j in range(5 if tone < 1 else 4):
                x, y = 11 + off + i * step, 11 + off + j * step
                a = math.degrees(math.atan2(y - _C, x - _C)) + 90 + u(-40, 40)
                out += _tleaf(sp, "ovate", x, y, a, size * 0.8, _shade(sp.leaf_color, tone))
    return out


_TOP_KIND = {
    "leucostele-terscheckii": "column",
    "opuntia-ficus-indica": "pads",
    "larrea-divaricata": "vase",
    "bulnesia-retama": "broom",
    "solanum-melongena": "bigleaf",
    "cucurbita-maxima": "runner",
    "thymus-vulgaris": "dotmat",
    "capsicum-baccatum": "tuft",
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
    "hibiscus-rosa-sinensis": "bigbush",
    "euonymus-japonicus": "edged",
    "buxus-sempervirens": "ball",
    "rosa-x-hybrida": "rosebush",
    "pyracantha-crenatoserrata": "arching",
    "ligustrum-ovalifolium": "hedge",
    "cyclamen-persicum": "marbled",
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
    "bigbush": _bigbush,
    "edged": _edged,
    "ball": _ball,
    "rosebush": _rosebush,
    "arching": _arching,
    "hedge": _hedge,
    "marbled": _marbled,
}


_ACCENTS_BY_KEY = {
    "zea-mays": _corn_accents,
    "cucurbita-pepo": _bush_squash_accents,
    "solanum-tuberosum": _potato_accents,
}


# One row per plant of the second nursery round. At the bottom because that
# module builds on the drawers above.
from saphi_art.topview_vivero import TOP as _TOP_VIVERO  # noqa: E402

_DRAWERS.update(_TOP_VIVERO)
_TOP_KIND.update({key: key for key in _TOP_VIVERO})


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
