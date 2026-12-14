"""The landing's root system: one continuous SVG drawn by scroll.

The hero patio (saphi_art.scene) is shown cropped at its soil line; right
under it this module draws the ground and the roots of those same five
plants, in the patio's own units (x = patio x, y = depth below the soil
line). Every root starts at a plant stem or on another root, tapers from
thick to hairline, and branches into secondary and tertiary rootlets with
a few root hairs at the tips. Some rootlets end exactly where a story
caption sits; near the bottom the tomato's and the lavender's roots
cross and tangle (the last caption: two plants fighting underground).

Two layouts share the plants: a narrow one (phones; the ground is as
wide as the patio) and a wide one (desktop; the ground also runs under
the hero copy, to the left of the patio).

Every stroke is its own <path pathLength="1"> so the page CSS can draw it
with stroke-dashoffset. Each carries its scroll window (--y0..--y1, the
depth where it starts and the deepest point it reaches): the scroll
timeline (or the JS fallback) draws it while the reading line crosses
that window, so the roots grow exactly as far as the reader scrolled.

Pure data + string building: no Django imports, nothing user-supplied.
"""

import math
import random
from dataclasses import dataclass
from functools import cache

# Stem x of each hero plant in patio units (saphi_art.scene._PLANTS:
# cell-left + half the scaled cell width). Pinned by a test.
STEMS = {
    "romero": 35.0,
    "tomate": 141.0,
    "lechuga": 201.0,
    "lavanda": 254.0,
    "zanahoria": 328.0,
}
PATIO_W = 360

# short class names keep the inline SVG light (hundreds of paths):
# r = a root stroke, b = the lavender's system (the rival plant),
# s = a secondary/tertiary rootlet, h = a root hair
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


@dataclass(frozen=True)
class Caption:
    """A caption card in layout units: left x, top y and width."""

    x: float
    y: float
    w: float


@dataclass(frozen=True)
class Main:
    """A plant's taproot: hand-placed waypoints, a taper, branch rules."""

    plant: str
    pts: tuple[tuple[float, float], ...]
    w0: float
    w1: float
    cls: str = _A
    # (waypoint index, tip) rootlets that end at a caption
    to_tips: tuple[tuple[int, tuple[float, float]], ...] = ()
    auto: float = 0.9  # chance of a secondary rootlet at each waypoint


@dataclass(frozen=True)
class Layout:
    name: str
    xmin: float
    width: float
    height: float
    mains: tuple[Main, ...]
    captions: tuple[Caption, ...]
    knot: tuple[float, float]
    # wide layout: the ground surface dips down-left of the patio
    slope: bool = False
    seed: int = 7
    # rootlets of both systems wrapping around each other at the knot:
    # (class, points) — each starts on a waypoint of its own main root
    tangle: tuple[tuple[str, tuple[tuple[float, float], ...]], ...] = ()


NARROW = Layout(
    name="narrow",
    xmin=0,
    width=360,
    height=1820,
    knot=(188, 806),
    captions=(
        Caption(15, 150, 226),
        Caption(119, 300, 226),
        Caption(15, 450, 226),
        Caption(119, 600, 226),
        Caption(15, 866, 226),
        # the turn: the heading, the one product mockup, two benefits
        Caption(30, 968, 300),
        Caption(30, 1078, 300),
        Caption(30, 1500, 262),
        Caption(68, 1640, 262),
    ),
    tangle=(
        (_A, ((188, 790), (170, 798), (158, 816), (168, 834), (190, 840))),
        (_B, ((186, 802), (204, 806), (216, 822), (206, 842), (184, 848))),
        (_A, ((206, 828), (190, 846), (170, 852), (154, 868))),
        (_B, ((164, 832), (180, 850), (202, 858), (218, 874))),
    ),
    mains=(
        Main(
            "tomate",
            (
                (141, 0),
                (137, 50),
                (126, 110),
                (118, 180),
                (128, 250),
                (118, 330),
                (104, 410),
                (110, 490),
                (132, 560),
                (146, 640),
                (168, 720),
                (188, 790),
                (206, 828),
                (198, 866),
                (174, 894),
            ),
            6,
            0.7,
            _A,
            to_tips=((4, (150, 296)), (8, (152, 596))),
        ),
        Main(
            "lavanda",
            (
                (254, 0),
                (256, 55),
                (246, 120),
                (232, 190),
                (244, 260),
                (252, 340),
                (238, 420),
                (244, 500),
                (250, 590),
                (236, 680),
                (212, 750),
                (186, 802),
                (164, 832),
                (174, 868),
                (202, 894),
            ),
            5.2,
            0.7,
            _B,
            to_tips=((2, (194, 146)), (6, (198, 446))),
        ),
        Main("romero", ((35, 0), (30, 40), (22, 90), (30, 140), (24, 190)), 5, 0.7),
        Main("zanahoria", ((328, 0), (331, 40), (326, 80), (334, 120)), 4, 0.6),
        # past the knot the two systems let go of each other and run down
        # the edges, framing the turn; their rootlets reach its messages
        Main(
            "tomate",
            (
                (174, 894),
                (140, 914),
                (92, 932),
                (46, 952),
                (22, 992),
                (16, 1090),
                (18, 1200),
                (14, 1320),
                (18, 1440),
                (14, 1530),
                (18, 1660),
                (16, 1780),
            ),
            2.6,
            0.5,
            _A,
            to_tips=((4, (30, 1000)), (9, (30, 1532))),
            auto=0.5,
        ),
        Main(
            "lavanda",
            (
                (202, 894),
                (236, 914),
                (284, 934),
                (322, 954),
                (342, 996),
                (346, 1100),
                (342, 1220),
                (346, 1340),
                (342, 1460),
                (346, 1580),
                (342, 1672),
                (344, 1780),
            ),
            2.4,
            0.5,
            _B,
            to_tips=((5, (330, 1100)), (10, (330, 1672))),
            auto=0.5,
        ),
    ),
)

WIDE_XMIN = -260.69  # the patio is the right 58% of the ground's width
WIDE = Layout(
    name="wide",
    xmin=WIDE_XMIN,
    width=PATIO_W - WIDE_XMIN,
    height=1150,
    knot=(-14, 598),
    slope=True,
    seed=11,
    captions=(
        Caption(-245, 62, 176),
        Caption(-205, 182, 176),
        Caption(-250, 302, 176),
        Caption(-210, 422, 176),
        Caption(-245, 574, 176),
        Caption(50, 664, 290),
        Caption(60, 744, 280),
        Caption(-250, 790, 176),
        Caption(-250, 930, 176),
    ),
    tangle=(
        (_A, ((-4, 582), (-22, 600), (-14, 620), (8, 622), (16, 606))),
        (_B, ((2, 600), (-8, 584), (-30, 584), (-40, 600), (-30, 614))),
        (_A, ((-28, 598), (-10, 610), (4, 640), (-6, 662))),
        (_B, ((-24, 590), (-2, 612), (-18, 636), (-40, 640))),
    ),
    mains=(
        Main(
            "romero",
            ((35, 0), (30, 40), (18, 82), (6, 130), (8, 190), (0, 250), (-8, 310), (2, 352)),
            4.6,
            0.7,
            _A,
            to_tips=((1, (-62, 80)), (6, (-66, 320))),
        ),
        Main(
            "tomate",
            (
                (141, 0),
                (138, 50),
                (128, 110),
                (112, 170),
                (98, 232),
                (90, 300),
                (80, 370),
                (66, 440),
                (46, 506),
                (20, 556),
                (-4, 582),
                (-28, 598),
                (-36, 622),
                (-16, 642),
                (4, 630),
            ),
            6,
            0.7,
            _A,
            to_tips=((3, (-22, 200)), (6, (-26, 440))),
        ),
        Main(
            "lavanda",
            (
                (254, 0),
                (258, 60),
                (250, 130),
                (236, 210),
                (214, 290),
                (182, 370),
                (146, 440),
                (104, 500),
                (62, 548),
                (32, 580),
                (2, 600),
                (-24, 590),
                (-42, 604),
                (-32, 630),
                (-8, 652),
            ),
            5.4,
            0.7,
            _B,
        ),
        Main("zanahoria", ((328, 0), (331, 44), (324, 92), (334, 140), (326, 190)), 4.5, 0.6),
        Main(
            "tomate",
            (
                (4, 630),
                (20, 652),
                (34, 684),
                (30, 740),
                (16, 800),
                (8, 880),
                (14, 960),
                (6, 1040),
                (10, 1110),
            ),
            2.6,
            0.5,
            _A,
            to_tips=((2, (48, 690)), (3, (58, 772))),
            auto=0.5,
        ),
        Main(
            "lavanda",
            (
                (-8, 652),
                (-30, 678),
                (-50, 720),
                (-60, 790),
                (-56, 860),
                (-62, 950),
                (-58, 1030),
                (-60, 1110),
            ),
            2.4,
            0.5,
            _B,
            to_tips=((3, (-74, 818)), (5, (-74, 958))),
            auto=0.5,
        ),
    ),
)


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


def _lettuce(g: _Grower):
    """Lettuce: a shallow fibrous tuft instead of a taproot."""
    x = STEMS["lechuga"]
    for dx, depth in ((-24, 38), (-11, 52), (2, 58), (14, 50), (26, 36)):
        g.root(((x, 0), (x + dx * 0.4, depth * 0.45), (x + dx, depth)), 1.7, 0.4, _A, depth=1)


@cache
def segments(layout_name: str) -> tuple[Segment, ...]:
    lay = NARROW if layout_name == "narrow" else WIDE
    g = _Grower(lay.seed)
    jit = random.Random(lay.seed * 7)  # noqa: S311 - deterministic art
    for m in lay.mains:
        # a little wiggle so no root looks ruled; the start (the stem) and
        # the waypoints that carry caption rootlets or tangles stay put
        fixed = {0, len(m.pts) - 1, *(i for i, _ in m.to_tips)}
        fixed |= {i for i, p in enumerate(m.pts) for _, t in lay.tangle if t[0] == p}
        pts = tuple(
            p if i in fixed else (p[0] + jit.uniform(-5, 5), p[1] + jit.uniform(-3, 3))
            for i, p in enumerate(m.pts)
        )
        g.root(pts, m.w0, m.w1, m.cls, tips=m.to_tips, auto=m.auto)
    for cls, pts in lay.tangle:
        g.root(pts, 1.8, 0.5, cls + " s", depth=1, auto=0.6)
    _lettuce(g)
    return tuple(g.segs)


def _earth(lay: Layout) -> str:
    """The ground: soft strata, pebbles and bits, fading into the page."""
    x0, w, h = lay.xmin, lay.width, lay.height
    rng = random.Random(lay.seed * 31)  # noqa: S311 - deterministic art
    gid = f"lv-soil-{lay.name}"
    defs = (
        f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" style="stop-color:var(--lv-earth)"/>'
        '<stop offset=".72" style="stop-color:var(--lv-earth);stop-opacity:.75"/>'
        '<stop offset="1" style="stop-color:var(--lv-earth);stop-opacity:0"/>'
        "</linearGradient>"
    )
    if lay.slope:
        # surface: flush with the patio's soil line under it, then dipping
        # softly down-left under the hero copy
        top = f"M{_n(PATIO_W)} 0H0C-60 0 -110 14 -160 28S-226 44 {_n(x0)} 48"
        shape = f"{top}V{h}H{_n(PATIO_W)}Z"
        surface = (
            f'<path d="{top}" fill="none" stroke="var(--soil)" stroke-width="2" '
            f'stroke-linecap="round" opacity=".55"/>'
        )
        # a soft horizontal feather on the far left
        fid = f"lv-feather-{lay.name}"
        defs += (
            f'<linearGradient id="{fid}g" x1="0" x2="1"><stop offset="0" stop-color="#000"/>'
            f'<stop offset=".16" stop-color="#fff"/><stop offset=".86" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#000"/></linearGradient>'
            f'<mask id="{fid}" maskUnits="userSpaceOnUse" x="{_n(x0)}" y="0" '
            f'width="{_n(w)}" height="{h}"><rect x="{_n(x0)}" width="{_n(w)}" '
            f'height="{h}" fill="url(#{fid}g)"/></mask>'
        )
        mask = f' mask="url(#{fid})"'
    else:
        shape = f"M{_n(x0)} 0H{_n(x0 + w)}V{h}H{_n(x0)}Z"
        surface = ""
        mask = ""
    # strata: three wavy bands a shade darker, each fading out at the sides
    strata = "".join(
        f'<path d="M{_n(x0)} {y}C{_n(x0 + w * 0.3)} {y - 16} {_n(x0 + w * 0.6)} {y + 18} '
        f"{_n(x0 + w)} {y - 4}V{y + band}C{_n(x0 + w * 0.6)} {y + band + 14} "
        f'{_n(x0 + w * 0.3)} {y + band - 12} {_n(x0)} {y + band}Z" '
        f'fill="var(--soil)" opacity="{op}"/>'
        for y, band, op in (
            (h * 0.22, 46, 0.05),
            (h * 0.5, 64, 0.06),
            (h * 0.76, 52, 0.045),
        )
    )
    bits = []
    for _ in range(int(w * h / 5200)):
        x = rng.uniform(x0 + 8, x0 + w - 8)
        y = rng.uniform(16, h * 0.92)
        if lay.slope and x < 0 and y < 48 * (x / x0) ** 0.8 + 10:
            continue  # above the dipping surface
        kind = rng.random()
        if kind < 0.55:
            rx, ry = rng.uniform(2, 6), rng.uniform(1.6, 4)
            bits.append(
                f'<ellipse cx="{_n(x)}" cy="{_n(y)}" rx="{_n(rx)}" ry="{_n(ry)}" '
                f'transform="rotate({rng.randint(-40, 40)} {_n(x)} {_n(y)})" '
                f'fill="var(--soil)" opacity="{rng.uniform(0.1, 0.22):.2f}"/>'
            )
        elif kind < 0.85:
            bits.append(
                f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(rng.uniform(0.8, 1.6))}" '
                f'fill="var(--soil)" opacity=".28"/>'
            )
        else:  # a twig or a seed husk
            ang = rng.uniform(0, math.pi)
            ln = rng.uniform(5, 10)
            bits.append(
                f'<path d="M{_n(x)} {_n(y)}l{_n(math.cos(ang) * ln)} {_n(math.sin(ang) * ln)}" '
                f'stroke="var(--soil)" stroke-width="1.2" stroke-linecap="round" opacity=".22"/>'
            )
    return (
        f"<defs>{defs}</defs><g{mask}>"
        f'<path class="lv-earth" d="{shape}" fill="url(#{gid})"/>'
        f'<g opacity=".9">{strata}</g>{"".join(bits)}{surface}</g>'
    )


@cache
def roots_svg(layout_name: str = "narrow") -> str:
    """One layout's ground + root system, themed by the app's CSS tokens."""
    lay = NARROW if layout_name == "narrow" else WIDE
    kx, ky = lay.knot
    knot = (
        f'<g class="lv-knot" style="--y0:{ky - 44};--y1:{ky}">'
        f'<circle cx="{kx}" cy="{ky}" r="40" fill="var(--crit-bg)"/>'
        f'<circle cx="{kx}" cy="{ky}" r="40" fill="none" stroke="var(--crit)" '
        f'stroke-width="1.4" stroke-dasharray="4 5" opacity=".7"/></g>'
    )
    paths = "".join(
        f'<path class="{s.cls}" d="{s.d}" stroke-width="{s.width:g}" pathLength="1" '
        f'style="--y0:{_n(s.y0)};--y1:{_n(s.y1)}"/>'
        for s in segments(layout_name)
    )
    tips = "".join(
        f'<circle class="lv-tip" cx="{_n(x)}" cy="{_n(y)}" r="2.6" '
        f'style="--y0:{_n(y - 24)};--y1:{_n(y)}"/>'
        for x, y in caption_tips(layout_name)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{_n(lay.xmin)} 0 {_n(lay.width)} {lay.height}" '
        f'class="lv-roots-art lv-roots-{lay.name}" style="--vw:{_n(lay.width)}" '
        f'focusable="false" aria-hidden="true">'
        f'{_earth(lay)}{knot}<g fill="none" stroke-linecap="round">{paths}</g>{tips}</svg>'
    )


def caption_tips(layout_name: str) -> list[tuple[float, float]]:
    lay = NARROW if layout_name == "narrow" else WIDE
    return [tip for m in lay.mains for _, tip in m.to_tips]


def beat_styles() -> list[str]:
    """Inline CSS placing each caption card in both layouts (percent of the
    ground box): --nx/--ny/--nw narrow, --wx/--wy/--ww wide."""
    out = []
    for n, w in zip(NARROW.captions, WIDE.captions, strict=True):
        out.append(
            f"--nx:{(n.x - NARROW.xmin) / NARROW.width * 100:.2f}%;"
            f"--ny:{n.y / NARROW.height * 100:.2f}%;"
            f"--nw:{n.w / NARROW.width * 100:.2f}%;"
            f"--wx:{(w.x - WIDE.xmin) / WIDE.width * 100:.2f}%;"
            f"--wy:{w.y / WIDE.height * 100:.2f}%;"
            f"--ww:{w.w / WIDE.width * 100:.2f}%"
        )
    return out


# --- "Más plantas": the drifting band of real catalog art --------------
# (species key, stage drawn). Natives of Cuyo first in each pair, then a
# vegetable, so the band alternates. Keys missing from the art library
# (natives arriving in later catalog updates) are skipped, so the band
# grows on its own as saphi_art gains species.
NATIVES = (
    ("erythrina-crista-galli", "flor"),  # ceibo
    ("larrea-divaricata", "flor"),  # jarilla
    ("nassella-tenuissima", "flor"),  # flechilla
    ("prosopis-flexuosa", "fruto"),  # algarrobo
    ("passiflora-caerulea", "flor"),  # mburucuyá
    ("geoffroea-decorticans", "flor"),  # chañar
    ("schinus-areira", "fruto"),  # aguaribay
)
EDIBLES = (
    ("solanum-lycopersicum", "fruto"),
    ("fragaria-x-ananassa", "fruto"),
    ("cucurbita-pepo", "fruto"),
    ("zea-mays", "fruto"),
    ("capsicum-annuum", "fruto"),
    ("lactuca-sativa", "crecimiento"),
    ("ocimum-basilicum", "crecimiento"),
    ("phaseolus-vulgaris", "fruto"),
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
