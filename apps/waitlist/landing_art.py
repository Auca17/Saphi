"""The landing's art: four underground panels and the plant band.

"Lo que no se ve": four small side-view cross-sections that explain, with
pictures and one short line each, what happens under the soil of a patio:

- pelean: two plants set too close, their roots fighting for the same
  water (the overlap is marked);
- nogal: a walnut's roots reach far past its crown and hold back the
  tomato planted inside that reach;
- hondas: a deep-rooted tomato and a shallow lettuce share a bed without
  competing (each drinks at its own depth);
- arbol: a peach tree's roots run past its shade line and under a bed.

Plants above the soil are the app's own catalog art (saphi_art); the
roots are drawn here with a small grower: every root starts at a stem or
on a point another root already reached, tapers from thick to hairline,
and branches into rootlets with root hairs at the tips. Every stroke is
its own <path pathLength="1"> so landing.css can draw it in when the
panel scrolls into view (and leaves it drawn without JS or under reduced
motion).

Pure data + string building: no Django imports, nothing user-supplied.
"""

import math
import random
from dataclasses import dataclass
from functools import cache

from saphi_art.render import SY, H, W, plant_inner_svg

PANEL_W, PANEL_H, SOIL = 240, 200, 88

# short class names keep the inline SVG light: r = a root stroke,
# b = the rival / second plant's system, s = a secondary rootlet,
# h = a root hair
_A = "r"
_B = "r b"


@dataclass(frozen=True)
class Segment:
    d: str
    width: float
    cls: str
    start: tuple[float, float]
    end: tuple[float, float]
    y0: float
    y1: float


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _cubics(pts):
    """Catmull-Rom through the points as cubic Bézier pieces."""
    p = [pts[0], *pts, pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append((p1, c1, c2, p2))
    return out


def _n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _pt(p) -> str:
    # whole units: a unit is at most ~2 px on screen, and integers keep
    # the inline SVG (hundreds of paths) light
    return f"{round(p[0])} {round(p[1])}"


class _Grower:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)  # noqa: S311 - deterministic art, not crypto
        self.segs: list[Segment] = []

    def _seg(self, d, width, cls, start, end, ys):
        y0 = start[1]
        y1 = max(y0 + 3, *ys)
        self.segs.append(Segment(d, round(width, 2), cls, start, end, y0, y1))

    def root(self, pts, w0, w1, cls, *, depth=0, tips=(), auto=0.0):
        """One tapering root through `pts`; branches below it."""
        pieces = _cubics(pts)
        n = len(pieces)
        widths = [w0 + (w1 - w0) * i / n for i in range(n + 1)]
        for i, (a, c1, c2, b) in enumerate(pieces):
            w = (widths[i] + widths[i + 1]) / 2
            self._seg(
                f"M{_pt(a)}C{_pt(c1)} {_pt(c2)} {_pt(b)}",
                w,
                cls,
                a,
                b,
                (a[1], c1[1], c2[1], b[1]),
            )
        tip_at = dict(tips)
        side = 1 if self.rng.random() < 0.5 else -1
        for i in range(1, n):
            if i in tip_at:
                self.reach(pts[i], tip_at[i], widths[i], cls)
            elif depth < 2 and self.rng.random() < auto:
                side = -side
                self.side_root(pts, i, widths[i], cls, side, depth)
        self.hairs(pts[-1], pts[-1][0] - pts[-2][0], cls)

    def side_root(self, pts, i, w, cls, side, depth):
        """A secondary (or tertiary) rootlet leaving waypoint i."""
        rng = self.rng
        a, b = pts[i - 1], pts[i + 1] if i + 1 < len(pts) else pts[i]
        tx, ty = _sub(b, a)
        ang = math.atan2(ty, tx) + side * math.radians(rng.uniform(48, 78))
        dx, dy = math.cos(ang), max(0.25, math.sin(ang))
        k = math.hypot(dx, dy)
        dx, dy = dx / k, dy / k
        length = (rng.uniform(26, 52) if depth == 0 else rng.uniform(9, 18)) * (0.7 + w / 10)
        s = pts[i]
        mid = (
            s[0] + dx * length * 0.5 - dy * rng.uniform(-4, 4),
            s[1] + dy * length * 0.5 + length * 0.08,
        )
        end = (s[0] + dx * length, s[1] + dy * length + length * 0.25)
        sub = (s, mid, end)
        self.root(
            sub,
            max(0.5, w * 0.48),
            0.35,
            cls + " s" if depth == 0 else cls + " h",
            depth=depth + 1,
            auto=0.7 if depth == 0 else 0.0,
        )

    def reach(self, s, tip, w, cls):
        """A rootlet that grows from s and ends exactly at a caption tip."""
        bow = (s[1] - tip[1]) * 0.08 + 10
        mid = ((s[0] + tip[0]) / 2, (s[1] + tip[1]) / 2 + bow)
        if mid[1] < s[1]:
            mid = (mid[0], s[1] + 6)
        self.root((s, mid, tip), max(0.9, w * 0.5), 0.6, cls + " s", depth=1, auto=0.9)

    def hairs(self, tip, dirx, cls):
        """A few root hairs fanning out of a tip (one path)."""
        rng = self.rng
        parts = []
        for _ in range(3):
            ang = math.radians(rng.uniform(30, 150))
            ln = rng.uniform(3, 6)
            parts.append(
                f"M{_pt(tip)}l{_n(math.cos(ang) * ln + dirx * 0.05)} {_n(math.sin(ang) * ln)}"
            )
        self._seg("".join(parts), 0.35, cls + " h", tip, tip, (tip[1] + 6,))


# --- "Lo que no se ve": four underground panels ------------------------


@dataclass(frozen=True)
class Plant:
    key: str
    stage: str
    stem: float  # stem x in panel units
    scale: float
    cls: str = ""  # e.g. "lx-sick": the plant that suffers


@dataclass(frozen=True)
class Panel:
    key: str
    caption: str  # one short visible line
    label: str  # the full picture, for screen readers
    tone: str  # "crit" (a problem) | "good" (fine as it is)
    plants: tuple[Plant, ...]
    # (points, w0, w1, class, auto): roots in soil units (y = depth)
    roots: tuple[tuple[tuple[tuple[float, float], ...], float, float, str, float], ...]
    seed: int


def _main(x, depth, wob=4):
    """A main root's waypoints straight down from the stem at x."""
    n = 4
    return tuple((x + (wob if i % 2 else -wob) * (i > 0), depth * i / n) for i in range(n + 1))


PANELS = (
    Panel(
        "pelean",
        "Muy juntas, se roban el agua",
        "Un zapallito y un pimiento plantados muy cerca: abajo, sus raíces se cruzan "
        "y se pelean por la misma agua.",
        "crit",
        (
            Plant("capsicum-annuum", "fruto", 74, 0.78),
            Plant("cucurbita-pepo", "fruto", 164, 0.8),
        ),
        (
            (((74, 0), (72, 22), (77, 46), (73, 72), (76, 96)), 3.2, 0.6, _A, 0.6),
            (((72, 22), (92, 30), (112, 40), (134, 52)), 1.9, 0.5, _A + " s", 0.5),
            (((77, 46), (98, 54), (118, 62), (140, 74)), 1.6, 0.45, _A + " s", 0.5),
            (((164, 0), (166, 20), (161, 42), (165, 66)), 3, 0.6, _B, 0.6),
            (((166, 20), (146, 28), (126, 38), (102, 46)), 1.9, 0.5, _B + " s", 0.5),
            (((161, 42), (140, 52), (120, 58), (98, 70)), 1.6, 0.45, _B + " s", 0.5),
        ),
        3,
    ),
    Panel(
        "nogal",
        "El nogal frena al tomate",
        "Un nogal y, lejos de su copa, un tomate decaído: las raíces del nogal llegan "
        "hasta el tomate y no lo dejan crecer.",
        "crit",
        (
            Plant("juglans-regia", "fruto", 50, 0.66),
            Plant("solanum-lycopersicum", "crecimiento", 196, 0.72, "lx-sick"),
        ),
        (
            (((50, 0), (47, 30), (54, 64), (49, 100), (52, 112)), 5, 0.6, _A, 0.5),
            (((50, 0), (92, 10), (142, 16), (190, 22), (226, 30)), 3, 0.5, _A, 0.7),
            (((47, 30), (96, 42), (150, 52), (204, 58)), 2.4, 0.45, _A, 0.7),
            (((54, 64), (26, 74), (8, 84)), 2, 0.4, _A + " s", 0.4),
            (((196, 0), (194, 10), (197, 20)), 1.4, 0.45, _B, 0.0),
            (((196, 0), (186, 10), (180, 18)), 1, 0.35, _B + " s", 0.0),
            (((196, 0), (206, 10), (212, 17)), 1, 0.35, _B + " s", 0.0),
        ),
        5,
    ),
    Panel(
        "hondas",
        "Una honda y una corta: conviven",
        "Un tomate de raíz honda al lado de una lechuga de raíz corta: cada una toma "
        "agua a su profundidad y no se molestan.",
        "good",
        (
            Plant("solanum-lycopersicum", "fruto", 82, 0.72),
            Plant("lactuca-sativa", "fruto", 166, 0.8),
        ),
        (
            (((82, 0), (79, 28), (85, 56), (80, 84), (83, 108)), 4, 0.5, _A, 0.8),
            (((166, 0), (150, 12), (140, 22)), 1.6, 0.4, _B, 0.0),
            (((166, 0), (160, 14), (156, 26)), 1.6, 0.4, _B, 0.0),
            (((166, 0), (167, 14), (166, 28)), 1.6, 0.4, _B, 0.0),
            (((166, 0), (174, 14), (178, 26)), 1.6, 0.4, _B, 0.0),
            (((166, 0), (182, 12), (192, 22)), 1.6, 0.4, _B, 0.0),
        ),
        9,
    ),
    Panel(
        "arbol",
        "Sus raíces pasan bajo el cantero",
        "Un durazno al lado de un cantero de lechugas: su sombra no llega al cantero, "
        "pero sus raíces sí, y pasan por debajo.",
        "crit",
        (
            Plant("prunus-persica", "fruto", 48, 0.66),
            Plant("lactuca-sativa", "fruto", 168, 0.56),
            Plant("lactuca-sativa", "fruto", 206, 0.56),
        ),
        (
            (((48, 0), (46, 30), (52, 62), (47, 96), (50, 110)), 5, 0.6, _A, 0.5),
            (((48, 0), (96, 12), (148, 20), (196, 26), (232, 32)), 3, 0.5, _A, 0.7),
            (((46, 30), (100, 44), (156, 52), (222, 60)), 2.4, 0.45, _A, 0.7),
            (((168, 0), (166, 8), (169, 15)), 1, 0.35, _B, 0.0),
            (((206, 0), (204, 8), (207, 15)), 1, 0.35, _B, 0.0),
        ),
        13,
    ),
)


def panel_segments(panel: Panel) -> tuple[Segment, ...]:
    g = _Grower(panel.seed)
    for pts, w0, w1, cls, auto in panel.roots:
        g.root(pts, w0, w1, cls, depth=1 if " s" in cls else 0, auto=auto)
    return tuple(g.segs)


def _cell(p: Plant) -> str:
    return (
        f'<svg class="lx-plant {p.cls}" x="{_n(p.stem - W / 2 * p.scale)}" '
        f'y="{_n(SOIL - SY * p.scale)}" width="{_n(W * p.scale)}" height="{_n(H * p.scale)}" '
        f'viewBox="0 0 {W} {H}" style="overflow:visible">{plant_inner_svg(p.key, p.stage)}</svg>'
    )


def _ground(seed: int) -> str:
    rng = random.Random(seed * 31)  # noqa: S311 - deterministic art, not crypto
    bits = "".join(
        f'<ellipse cx="{rng.uniform(8, PANEL_W - 8):.0f}" '
        f'cy="{rng.uniform(SOIL + 10, PANEL_H - 6):.0f}" '
        f'rx="{rng.uniform(1.6, 4):.1f}" ry="{rng.uniform(1.2, 2.6):.1f}" '
        f'fill="var(--soil)" opacity="{rng.uniform(0.1, 0.2):.2f}"/>'
        for _ in range(12)
    )
    band = (
        f'<path d="M0 {SOIL + 52}C60 {SOIL + 40} 150 {SOIL + 66} {PANEL_W} {SOIL + 50}'
        f'V{SOIL + 82}C150 {SOIL + 96} 70 {SOIL + 74} 0 {SOIL + 86}Z" '
        f'fill="var(--soil)" opacity=".06"/>'
    )
    return (
        f'<rect class="lx-earth" y="{SOIL}" width="{PANEL_W}" height="{PANEL_H - SOIL}" '
        f'fill="var(--lv-earth)"/>{band}{bits}'
    )


def _marks(panel: Panel) -> str:
    """The diagram layer: what the reader should look at."""
    dash = 'stroke-width="1.4" stroke-dasharray="4 4"'
    if panel.key == "pelean":
        return (
            f'<ellipse class="lx-mark lx-pulse" cx="118" cy="{SOIL + 52}" rx="30" ry="24" '
            f'fill="var(--crit-bg)" stroke="var(--crit)" {dash}/>'
        )
    if panel.key == "nogal":
        # the walnut's reach: a tinted zone in the soil, far wider than its crown
        return (
            '<defs><radialGradient id="lx-juglone" cx="0" cy="0" r="1" '
            f'gradientTransform="translate(50 {SOIL}) scale(196 92)" '
            'gradientUnits="userSpaceOnUse">'
            '<stop offset=".55" style="stop-color:var(--lv-rival);stop-opacity:.22"/>'
            '<stop offset="1" style="stop-color:var(--lv-rival);stop-opacity:0"/>'
            "</radialGradient></defs>"
            f'<rect class="lx-mark" y="{SOIL}" width="{PANEL_W}" height="{PANEL_H - SOIL}" '
            'fill="url(#lx-juglone)"/>'
        )
    if panel.key == "hondas":
        return "".join(
            f'<path class="lx-mark" d="M{x0} {SOIL + y}H{x1}" stroke="var(--leaf)" fill="none" '
            f'{dash} opacity=".55"/>'
            for x0, x1, y in ((128, 204, 30), (44, 120, 112))
        )
    # arbol: the shade line under the crown edge, and the bed the roots reach
    return (
        f'<path class="lx-mark" d="M84 14V{SOIL + 104}" stroke="var(--ink-3)" fill="none" '
        f'{dash} opacity=".6"/>'
        f'<rect class="lx-mark lx-pulse" x="146" y="{SOIL + 4}" width="86" height="64" rx="12" '
        f'fill="var(--crit-bg)" stroke="var(--crit)" {dash}/>'
        f'<rect x="146" y="{SOIL - 7}" width="86" height="8" rx="3" '
        'fill="var(--soil)" opacity=".45"/>'
    )


@cache
def panel_svg(key: str) -> str:
    panel = next(p for p in PANELS if p.key == key)
    paths = "".join(
        f'<path class="{s.cls}" d="{s.d}" stroke-width="{s.width:g}" pathLength="1"/>'
        for s in panel_segments(panel)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PANEL_W} {PANEL_H}" '
        f'class="lx-panel-art" role="img" aria-label="{panel.label}">'
        f'<clipPath id="lx-above-{key}"><rect y="-90" width="{PANEL_W}" height="{SOIL + 91}"/>'
        f"</clipPath>{_ground(panel.seed)}{_marks(panel)}"
        f'<g class="lx-roots" transform="translate(0 {SOIL})" fill="none" '
        f'stroke-linecap="round">{paths}</g>'
        f'<line x1="0" y1="{SOIL}" x2="{PANEL_W}" y2="{SOIL}" stroke="var(--soil)" '
        f'stroke-width="2" opacity=".7"/>'
        f'<g clip-path="url(#lx-above-{key})">{"".join(_cell(p) for p in panel.plants)}</g></svg>'
    )


def underground_panels() -> list[dict]:
    return [
        {"key": p.key, "caption": p.caption, "tone": p.tone, "svg": panel_svg(p.key)}
        for p in PANELS
    ]


# --- "Más plantas": the drifting band of real catalog art --------------
# (species key, stage drawn). Natives of Cuyo first in each pair, then a
# vegetable, so the band alternates, then the two aromatics. Twelve plants:
# each one is ~4 KB of inline SVG, and the catalog link carries the rest.
# Keys missing from the art library are skipped.
NATIVES = (
    ("erythrina-crista-galli", "flor"),  # ceibo
    ("larrea-divaricata", "flor"),  # jarilla
    ("nassella-tenuissima", "flor"),  # flechilla
    ("prosopis-flexuosa", "fruto"),  # algarrobo
    ("passiflora-caerulea", "flor"),  # mburucuyá
)
EDIBLES = (
    ("solanum-lycopersicum", "fruto"),
    ("fragaria-x-ananassa", "fruto"),
    ("cucurbita-pepo", "fruto"),
    ("zea-mays", "fruto"),
    ("capsicum-annuum", "fruto"),
)
GARDEN = (
    ("lavandula-angustifolia", "flor"),
    ("salvia-rosmarinus", "flor"),
)


@dataclass(frozen=True)
class BandPlant:
    key: str
    name: str
    stage: str
    tag: str  # Nativa / Huerta / Aromática


def band_plants() -> list[BandPlant]:
    """The band's plants, natives and vegetables interleaved."""
    from saphi_art.descriptors import SPECIES  # read-only use of the art library

    def known(pairs, tag):
        return [BandPlant(k, SPECIES[k].name, stage, tag) for k, stage in pairs if k in SPECIES]

    natives, edibles = known(NATIVES, "Nativa"), known(EDIBLES, "Huerta")
    out: list[BandPlant] = []
    for i in range(max(len(natives), len(edibles))):
        out += natives[i : i + 1] + edibles[i : i + 1]
    return out + known(GARDEN, "Aromática")
