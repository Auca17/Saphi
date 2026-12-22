"""Draw the produce icons: one SVG per edible crop in static/produce/.

The plant drawings (saphi_art) show how a plant grows; these show what you
pick from it, so a crop reads at 40 px in a list. Files, not inline SVG:
the browser keeps them and the pages stay light. Rebuild after editing:

    python scripts/build_produce.py
"""

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "produce"
G, GD, GL = "#5FA84A", "#3C7A34", "#8CCB66"


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") or "0"


class Icon:
    """A 64x64 canvas with a few shaded shapes."""

    def __init__(self):
        self.defs, self.body = [], []

    def add(self, s):
        self.body.append(s)
        return self

    def grad(self, light, mid, dark, cx=0.36, cy=0.3, r=0.78):
        i = f"g{len(self.defs)}"
        self.defs.append(
            f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">'
            f'<stop offset="0" stop-color="{light}"/><stop offset=".5" stop-color="{mid}"/>'
            f'<stop offset="1" stop-color="{dark}"/></radialGradient>'
        )
        return f"url(#{i})"

    def path(self, d, fill="none", stroke=None, w=0, extra=""):
        s = f' stroke="{stroke}" stroke-width="{w}" stroke-linecap="round"' if stroke else ""
        return self.add(f'<path d="{d}" fill="{fill}"{s}{extra}/>')

    def oval(self, x, y, rx, ry, fill, rot=0, extra=""):
        t = f' transform="rotate({n(rot)} {n(x)} {n(y)})"' if rot else ""
        return self.add(
            f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="{fill}"{t}{extra}/>'
        )

    def shine(self, x, y, rx, ry, rot=-30, o=0.4):
        return self.oval(x, y, rx, ry, "#fff", rot, f' opacity="{o}"')

    def leaf(self, x, y, ang, length, width, c=G, d=GD, rib=GL, veins=0):
        """A leaf with its base at x,y; ang 0 points up."""
        le, w = length, width
        half = f"M0 0C{n(w)} {n(-le * 0.2)} {n(w)} {n(-le * 0.7)} 0 {n(-le)}"
        s = (
            f'<g transform="translate({n(x)} {n(y)}) rotate({n(ang)})">'
            f'<path d="{half}C{n(-w)} {n(-le * 0.7)} {n(-w)} {n(-le * 0.2)} 0 0Z" fill="{c}"/>'
            f'<path d="{half}Z" fill="{d}" opacity=".55"/>'
        )
        v = f"M0 0V{n(-le * 0.88)}"
        for k in range(veins):
            t = -le * (0.22 + 0.55 * k / max(1, veins - 1 or 1))
            v += f"M0 {n(t)}L{n(w * 0.5)} {n(t - le * 0.12)}M0 {n(t)}L{n(-w * 0.5)} {n(t - le * 0.12)}"
        s += f'<path d="{v}" fill="none" stroke="{rib}" stroke-width=".9" stroke-linecap="round"/></g>'
        return self.add(s)

    def stem(self, d, w=2.6, c="#6B8E3D"):
        return self.path(d, stroke=c, w=w)

    def calyx(self, x, y, r, k=5, c=GD, up="#6DB553"):
        for i in range(k):
            a = -90 + (i - (k - 1) / 2) * (300 / k)
            self.leaf(x, y, a + 90, r, r * 0.3, up, c, c)
        return self.stem(f"M{n(x)} {n(y)}q0 -4 2 -7", 2.6, c)

    def svg(self):
        d = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{d}'
            f"{''.join(self.body)}</svg>\n"
        )


def tomate(i):
    i.oval(32, 37, 23, 20.5, i.grad("#FF8A66", "#E5432D", "#A8231B"))
    i.path("M20 21q-6 14 1 33M44 21q6 14-1 33", stroke="#A8231B", w=1.2, extra=' opacity=".25"')
    i.shine(21, 30, 4.5, 7.5, 28)
    i.calyx(32, 19, 13, 6)


def stone(i, cols, rx=20, ry=20, leaf=True, y=36):
    i.oval(32, y, rx, ry, i.grad(*cols))
    i.path(
        f"M33 {n(y - ry + 1)}q-9 {n(ry)} 1 {n(ry * 1.9)}",
        stroke=cols[2],
        w=1.6,
        extra=' opacity=".55"',
    )
    i.shine(23, y - 7, 3.6, 6, 30, 0.35)
    i.stem(f"M33 {n(y - ry + 2)}q0-5 3-9", 2.6, "#7A5A34")
    if leaf:
        i.leaf(35, y - ry - 2, 68, 21, 7.5, veins=3)


def durazno(i):
    stone(i, ("#FFD08A", "#F58A5B", "#C9473F"), 21, 20)


def damasco(i):
    stone(i, ("#FFDB8C", "#F6A03C", "#CF6A1E"), 18, 18.5)


def ciruelo(i):
    stone(i, ("#A581C8", "#6B3F8C", "#3A1D52"), 17, 20)


def membrillo(i):
    g = i.grad("#FFF0A0", "#E9C53C", "#AF8A1C")
    i.path("M32 17C40 15 43 22 46 30C52 42 46 57 32 57C18 57 12 42 18 30C21 22 24 15 32 17Z", g)
    i.path("M27 55q5-4 10 0M28 57q4-6 8 0", stroke="#8A6A1A", w=1.4)
    i.shine(23, 34, 3.6, 8, 18, 0.4)
    i.stem("M32 18q0-5 2-9", 2.6, "#7A5A34")
    i.leaf(33, 13, 72, 19, 7, veins=3)


def granado(i):
    i.path("M25 17L22 7L29 12L32 5L35 12L42 7L39 17Z", "#B8302C")
    i.oval(32, 37, 22, 21, i.grad("#FF8F78", "#D13B36", "#8A1B22"))
    i.path("M36 24C48 25 50 40 41 50C34 46 31 34 36 24Z", "#F7D9B0")
    for x, y in ((38, 29), (42, 32), (37, 34), (41, 37), (38, 40), (43, 41), (40, 45)):
        i.oval(x, y, 2.3, 2.8, "#B3173A", 20)
        i.oval(x - 0.6, y - 0.8, 0.7, 0.9, "#FF9DB0")
    i.shine(20, 31, 3.4, 7, 24, 0.35)


def higuera(i):
    i.path(
        "M32 8C34 18 51 26 50 41C49 52 41 58 32 58C23 58 15 52 14 41C13 26 30 18 32 8Z",
        i.grad("#A77BB0", "#6A3A6B", "#361B3C"),
    )
    i.path(
        "M32 14Q22 30 24 55M32 14Q42 30 40 55M32 14V57",
        stroke="#C9A6CF",
        w=1,
        extra=' opacity=".4"',
    )
    i.stem("M32 13q-1-5 1-9", 4, "#7F9A4C")
    i.shine(21, 37, 3, 7, 14, 0.25)


def nogal(i):
    i.oval(32, 35, 21, 23, i.grad("#E3BE86", "#B98448", "#74481F"))
    i.path("M32 12V58", stroke="#6B411C", w=2.2)
    i.path(
        "M27 18q-6 4-3 9t-5 8 3 8-1 8M22 24q-6 5-4 10M37 18q6 4 3 9t5 8-3 8 1 8M42 24q6 5 4 10",
        stroke="#7D5023",
        w=1.8,
    )
    i.shine(22, 24, 2.6, 5, 32, 0.3)


def olivo(i):
    i.stem("M10 12Q30 16 54 30", 2.4, "#7A6A3E")
    for x, y, a in ((18, 14, 20), (30, 17, 50), (42, 23, 30), (24, 15, 150), (50, 28, 100)):
        i.leaf(x, y, a, 19, 4, "#8FA56E", "#5F7848", "#C6D3A6")
    for x, y, c in (
        (25, 40, ("#C2CB6A", "#7F8E32", "#4C5A1C")),
        (44, 45, ("#8A6C93", "#4A3354", "#241629")),
    ):
        i.stem(f"M{x} {y - 10}q0-8 2-14", 1.8, "#7A6A3E")
        i.oval(x, y, 9.5, 12.5, i.grad(*c), 8)
        i.shine(x - 3.6, y - 5, 2, 3.6, 24, 0.45)


def arandano(i):
    i.leaf(33, 24, -52, 24, 8, veins=3)
    i.leaf(33, 24, 48, 24, 8, veins=3)
    for x, y, r in ((21, 40, 13), (43, 40, 13), (32, 49, 12)):
        i.oval(x, y, r, r, i.grad("#9DB1EA", "#4B5FB0", "#232E66"))
        pts = " ".join(
            f"{n(x + math.cos(math.radians(36 * k - 90)) * (5.4 if k % 2 == 0 else 2.6))},"
            f"{n(y - 2 + math.sin(math.radians(36 * k - 90)) * (5.4 if k % 2 == 0 else 2.6))}"
            for k in range(10)
        )
        i.add(f'<polygon points="{pts}" fill="#1D2654"/>')


def frutilla(i):
    i.path(
        "M32 59C20 53 9 38 12 26C14 17 25 16 32 19C39 16 50 17 52 26C55 38 44 53 32 59Z",
        i.grad("#FF8A7C", "#E0303F", "#9C1430"),
    )
    for x, y in (
        (20, 28),
        (28, 27),
        (37, 27),
        (45, 29),
        (23, 36),
        (32, 35),
        (41, 36),
        (27, 43),
        (36, 44),
        (32, 51),
    ):
        i.oval(x, y, 1.1, 1.7, "#FFE08A")
    i.calyx(32, 18, 14, 6)


def vid(i):
    i.leaf(32, 17, -62, 22, 10, veins=3)
    i.leaf(32, 17, 58, 20, 9, veins=3)
    i.stem("M32 22V8", 2.6, "#7A5A34")
    g = i.grad("#B58AD0", "#6D3B8C", "#371A4C")
    for x, y in (
        (21, 26),
        (32, 25),
        (43, 26),
        (16.5, 34),
        (26.5, 34),
        (37.5, 34),
        (47.5, 34),
        (21.5, 42),
        (32, 42),
        (42.5, 42),
        (27, 50),
        (37, 50),
        (32, 57),
    ):
        i.oval(x, y, 6.4, 6.4, g)


def tuna(i):
    i.oval(22, 43, 15, 18, i.grad("#9CD07A", "#5E9A48", "#32662F"), -14)
    i.path(
        "M14 34l-2-2M24 32l1-3M14 46l-3 1M23 45l1-3M28 54l3 1M19 55l-1 3", stroke="#EAF3D0", w=1.3
    )
    i.oval(43, 26, 12, 17, i.grad("#FF9F7A", "#D84B3C", "#8E2130"), 22)
    i.path("M45 10q5-1 9 4", stroke="#7F9A4C", w=3.4)
    for x, y in ((40, 18), (47, 22), (37, 27), (44, 30), (38, 36), (49, 31)):
        i.oval(x, y, 1.1, 1.1, "#FFE1A8")


def morron(i):
    i.path(
        "M32 18C41 12 54 18 52 31C51 45 45 57 38 57C35 57 34 55 32 55C30 55 29 57 26 57"
        "C19 57 13 45 12 31C10 18 23 12 32 18Z",
        i.grad("#FFE27A", "#F0A91F", "#B8650E"),
    )
    i.path("M32 19Q26 34 29 54M32 19Q40 34 36 54", stroke="#A85B0C", w=1.6, extra=' opacity=".45"')
    i.shine(19, 30, 3, 8, 8, 0.5)
    i.path("M22 18Q32 24 42 18Q38 13 32 14Q26 13 22 18Z", "#4F9140")
    i.stem("M32 15q-1-7 4-10", 4, "#4F9140")


def aji(i):
    i.path(
        "M41 16C50 18 51 30 43 40C34 51 20 58 8 56C20 52 27 43 29 32C31 22 34 15 41 16Z",
        i.grad("#FF9A5E", "#E2421F", "#98200F", 0.6, 0.25),
    )
    i.path("M38 21Q34 40 20 51", stroke="#fff", w=2.4, extra=' opacity=".4"')
    i.path("M31 22Q34 12 43 13Q51 15 50 24Q41 17 31 22Z", "#4F9140")
    i.stem("M42 14q0-6 6-9", 3.6, "#4F9140")


def berenjena(i):
    i.path(
        "M42 15C53 20 55 34 47 45C39 57 23 62 14 55C5 47 10 35 20 30C29 26 31 12 42 15Z",
        i.grad("#9A6BB8", "#54276E", "#251034", 0.4, 0.5),
    )
    i.path("M17 40Q18 35 25 33", stroke="#fff", w=3.4, extra=' opacity=".45"')
    i.path("M29 21Q32 10 44 11Q55 15 53 28Q48 21 44 24Q41 18 36 23Q34 18 29 21Z", "#5B9A48")
    i.stem("M45 13q1-6 7-8", 4, "#4F8A3E")


def pepino(i):
    i.add('<g transform="rotate(42 32 32)">')
    i.add(
        f'<rect x="21" y="4" width="22" height="56" rx="11" fill="'
        f'{i.grad("#8CCB66", "#4C9440", "#23592A")}"/>'
    )
    i.path("M27 11V53M32 8V56M37 11V53", stroke="#B9E08E", w=1.1, extra=' opacity=".5"')
    for x, y in ((25, 18), (34, 15), (39, 24), (29, 28), (35, 36), (26, 40), (38, 46), (31, 50)):
        i.oval(x, y, 1.1, 1.1, "#DDF2B8")
    i.add("</g>")
    i.oval(49, 13, 2.6, 2.2, "#E8C64A", 42)


def ribbed(i, cols, stem, y=38, ry=18, rx=25):
    light, mid, dark = cols
    g = i.grad(light, mid, dark)
    for k in (-1, 1):
        i.oval(32 + k * rx * 0.62, y, rx * 0.4, ry * 0.88, g)
    for k in (-1, 1):
        i.oval(32 + k * rx * 0.32, y, rx * 0.42, ry * 0.97, g)
    i.oval(32, y, rx * 0.36, ry, g)
    i.path(
        f"M{n(32 - rx * 0.3)} {n(y - ry * 0.85)}q-5 {n(ry)} 0 {n(ry * 1.7)}"
        f"M{n(32 + rx * 0.3)} {n(y - ry * 0.85)}q5 {n(ry)} 0 {n(ry * 1.7)}",
        stroke=dark,
        w=1.5,
        extra=' opacity=".6"',
    )
    i.shine(17, y - 6, 2.6, 6, 14, 0.4)
    i.stem(f"M32 {n(y - ry + 2)}q-1-7 5-10", 5, stem)


def zapallo(i):
    ribbed(i, ("#FFC46B", "#EC8A24", "#A84E0F"), "#7C8E46")


def zapallito(i):
    ribbed(i, ("#A9DA7E", "#5B9C45", "#2C622E"), "#C5CF8A", 39, 16, 24)


def maiz(i):
    i.add('<g transform="rotate(28 32 32)">')
    i.path("M32 2C42 6 43 30 40 46H24C21 30 22 6 32 2Z", i.grad("#FFF0A0", "#F2C531", "#C08712"))
    for r in range(10):
        y = 8 + r * 4.1
        for x in (-7.4, -3.7, 0, 3.7, 7.4):
            if abs(x) < 3 + r * 1.4:
                i.oval(32 + x, y, 1.65, 1.75, "#FFE27A" if (r + x) % 2 else "#F6D14B")
    i.leaf(31, 62, -20, 42, 11, "#7DBB55", "#4C8B3A", "#B9E08E")
    i.leaf(33, 62, 20, 44, 11, "#8CC864", "#4C8B3A", "#B9E08E")
    i.leaf(32, 63, 0, 26, 9, "#9AD171", "#5B9A48", "#D2EDB0")
    i.add("</g>")


def arveja(i):
    i.add('<g transform="rotate(-38 32 32)">')
    i.path("M3 32Q32 8 61 32Q32 56 3 32Z", "#4C9440")
    i.path("M7 32Q32 15 57 32Q32 47 7 32Z", "#2F6B2E")
    g = i.grad("#D4F09A", "#86C552", "#4A8A34")
    for x, r in ((17, 5), (26, 6.4), (37, 6.6), (47, 5.2)):
        i.oval(x, 32, r, r, g)
    i.path("M4 32Q32 60 60 32Q32 48 4 32Z", "#76BB54")
    i.stem("M60 32q4-1 5-5", 2.6)
    i.add("</g>")


def chaucha(i):
    for dx, c, d in ((-7, "#4F9440", "#2F6B2E"), (7, "#78BD52", "#3F8538")):
        i.path(
            f"M{46 + dx} 8C{54 + dx} 28 {36 + dx} 52 {14 + dx} 57C{24 + dx} 44 {38 + dx} 30"
            f" {46 + dx} 8Z",
            c,
        )
        i.path(f"M{45 + dx} 14Q{44 + dx} 38 {19 + dx} 54", stroke=d, w=1.4)
        for x, y in ((43, 24), (37, 35), (29, 45)):
            i.oval(x + dx, y, 2.6, 3.8, "#A8DC7C", 36, ' opacity=".75"')
        i.stem(f"M{46 + dx} 9q0-4 2-6", 2.6)


def tops(i, x, y, k=5, length=22, c=G, d=GD, rib=GL, spread=70, w=5):
    for j in range(k):
        a = -spread / 2 + spread * j / (k - 1)
        i.leaf(x, y, a, length * (1 - abs(a) / 260), w, c, d, rib, 2)


def zanahoria(i):
    i.add('<g transform="rotate(34 32 32)">')
    for a in (-34, -12, 12, 34):
        r = math.radians(a)
        i.stem(f"M32 22L{n(32 + math.sin(r) * 21)} {n(22 - math.cos(r) * 21)}", 2, GD)
        for t in (9, 14, 19):
            x, y = 32 + math.sin(r) * t, 22 - math.cos(r) * t
            i.leaf(x, y, a - 48, 7.5, 2.4)
            i.leaf(x, y, a + 48, 7.5, 2.4)
    i.path("M21 24Q32 16 43 24Q42 46 32 65Q22 46 21 24Z", i.grad("#FFC078", "#F0832A", "#B8500F"))
    i.path("M22 31h7M35 36h6M24 42h6M33 48h4", stroke="#B8500F", w=1.4, extra=' opacity=".7"')
    i.add("</g>")


def remolacha(i):
    tops(i, 32, 30, 5, 28, "#5C9C48", "#386F34", "#C2355E", 84, 6)
    i.path(
        "M32 25C45 23 51 33 47 42C44 50 36 52 33 62Q32 64 31 62C28 52 20 50 17 42C13 33 19 23 32 25Z",
        i.grad("#D8628C", "#8E2350", "#4F0E2C"),
    )
    i.path("M20 41q12 5 24 0M24 47q8 3 16 0", stroke="#4F0E2C", w=1.2, extra=' opacity=".5"')
    i.shine(23, 34, 2.6, 5, 24, 0.3)


def rabanito(i):
    tops(i, 32, 30, 5, 28, w=6.5, spread=80)
    i.path(
        "M32 26C46 24 49 40 39 47C35 50 34 56 34 63Q32 60 30 50C15 44 17 24 32 26Z",
        i.grad("#FF97B8", "#DB2E68", "#8E1240"),
    )
    i.path("M28 48Q33 50 38 47Q34 53 34 63Q32 59 30 50Z", "#FBE9EE")
    i.shine(24, 34, 2.8, 4.6, 24, 0.5)


def papa(i):
    i.path(
        "M14 26C20 13 38 12 48 21C58 30 56 47 43 52C31 57 14 55 9 44C6 37 11 33 14 26Z",
        i.grad("#F3DAA6", "#CFA262", "#8E6432"),
    )
    i.path(
        "M21 29q3-2 5 0M38 25q3-1 4 1M30 40q3-2 5 0M44 38q3-1 4 1M18 43q3-1 4 1",
        stroke="#85592A",
        w=1.9,
    )
    i.shine(24, 23, 6, 2.6, -24, 0.35)


def bulb(i, cols, line, shoots):
    if shoots:
        i.stem("M29 18Q27 9 22 4M32 18V3M35 18Q38 9 43 5", 3.4, "#7FB356")
    i.path(
        "M32 14C35 24 54 26 52 41C51 52 41 56 32 56C23 56 13 52 12 41C10 26 29 24 32 14Z",
        i.grad(*cols),
    )
    i.path(
        "M32 17Q21 32 27 55M32 17Q43 32 37 55M31 20Q14 34 20 51M33 20Q50 34 44 51",
        stroke=line,
        w=1.3,
        extra=' opacity=".6"',
    )
    i.path("M28 56l-2 5M32 56v6M36 56l2 5", stroke="#B79B6C", w=1.4)
    i.shine(21, 37, 2.4, 6, 18, 0.5)


def cebolla(i):
    bulb(i, ("#FBE3B0", "#D59A4A", "#94591E"), "#8A4F18", True)


def ajo(i):
    bulb(i, ("#FFFFFF", "#EFE6DA", "#B9A6B0"), "#A58AA0", False)
    i.path("M31 16q-1-8 2-12", stroke="#D9CDB6", w=5)


def lechuga(i):
    rnd = random.Random(4)  # noqa: S311 — drawing jitter
    for r, count, size, c in (
        (17, 11, 9.5, "#4F9A3E"),
        (12.5, 9, 8.6, "#74B94E"),
        (7.5, 7, 7.4, "#A0D66A"),
        (2.5, 4, 5.6, "#D3F09B"),
    ):
        for k in range(count):
            a = 2 * math.pi * k / count + r
            i.oval(
                32 + math.cos(a) * r,
                34 + math.sin(a) * r * 0.86,
                size + rnd.random(),
                size * 0.9,
                c,
            )
        for k in range(count):
            a = 2 * math.pi * k / count + r + 0.25
            x, y = 32 + math.cos(a) * r, 34 + math.sin(a) * r * 0.86
            i.path(
                f"M{n(32 + math.cos(a) * r * 0.45)} {n(34 + math.sin(a) * r * 0.4)}L{n(x)} {n(y)}",
                stroke="#E6F8C4",
                w=1.1,
                extra=' opacity=".55"',
            )


def acelga(i):
    for x, a, le in ((22, -26, 40), (42, 26, 40), (32, 0, 46)):
        i.leaf(x, 48, a, le, 15, "#4E9A42", "#2C6B30", "#F3F3DA", 4)
    i.path("M20 46Q25 52 28 62H36Q39 52 44 46L38 44L32 50L26 44Z", "#F4F4E2")
    i.path("M29 51V61M35 51V61", stroke="#C9D3A6", w=1.3)


def espinaca(i):
    i.stem("M32 60Q26 48 18 38M32 60V34M32 60Q38 48 46 38", 3, "#8CC26A")
    i.leaf(20, 44, -34, 30, 11, "#3F8A45", "#235C30", "#8CC87A", 3)
    i.leaf(44, 44, 34, 30, 11, "#3F8A45", "#235C30", "#8CC87A", 3)
    i.leaf(32, 46, 0, 42, 13, "#55A352", "#2D6F38", "#A8DA8E", 4)


def rucula(i):
    for x, a, c in ((26, -30, "#4F9440"), (38, 30, "#4F9440"), (32, 0, "#6DB54E")):
        i.add(f'<g transform="translate({x} 60) rotate({a})">')
        i.path(
            "M0 0C-3-8-8-8-9-14C-5-15-4-16-3-19C-9-20-12-23-12-28C-8-28-5-29-4-32C-11-35-10-48 0-54"
            "C10-48 11-35 4-32C5-29 8-28 12-28C12-23 9-20 3-19C4-16 5-15 9-14C8-8 3-8 0 0Z",
            c,
        )
        i.path("M0 0V-46M0-20L-7-25M0-20L7-25M0-34L-5-40M0-34L5-40", stroke="#C6E8A0", w=1.2)
        i.add("</g>")


def perejil(i):
    i.stem("M32 61Q31 46 32 30M32 50Q22 44 15 34M32 50Q42 44 49 34", 2.6, "#6DB553")
    for x, y, r in ((32, 19, 1.15), (14, 31, 0.92), (50, 31, 0.92)):
        for dx, dy, c in (
            (0, -7, "#5FB04A"),
            (-8, 2, "#439039"),
            (8, 2, "#439039"),
            (0, 3, "#78C45A"),
        ):
            for k in range(5):
                a = 2 * math.pi * k / 5 - math.pi / 2
                i.oval(
                    x + (dx + math.cos(a) * 4) * r,
                    y + (dy + math.sin(a) * 4) * r,
                    3.2 * r,
                    3.2 * r,
                    c,
                )


def albahaca(i):
    i.stem("M32 61V34", 3, "#6DB553")
    i.leaf(32, 42, -78, 27, 10.5, "#4FA03F", "#2F7432", "#A8DC7C", 3)
    i.leaf(32, 42, 78, 27, 10.5, "#4FA03F", "#2F7432", "#A8DC7C", 3)
    i.leaf(32, 38, -34, 31, 11, "#62B34A", "#388238", "#B9E890", 3)
    i.leaf(32, 38, 34, 31, 11, "#62B34A", "#388238", "#B9E890", 3)
    i.leaf(32, 34, 0, 20, 7.5, "#86CE60", "#4F9A40", "#D2F2AE", 2)


def sprig(i, length, width, pairs, c, d, rib, stem):
    for x0, a in ((32, 0), (31, -30), (33, 30)):
        i.add(f'<g transform="translate({x0} 61) rotate({a})">')
        h = 54 if a == 0 else 46
        i.stem(f"M0 0V{-h + 4}", 1.9, stem)
        for k in range(pairs):
            y = -h * (0.3 + 0.62 * k / (pairs - 1))
            s = 1 - 0.35 * k / pairs
            i.leaf(0, y, -58, length * s, width * s, c, d, rib)
            i.leaf(0, y, 58, length * s, width * s, c, d, rib)
        i.leaf(0, -h + 6, 0, length * 0.8, width * 0.7, rib, c, rib)
        i.add("</g>")


def oregano(i):
    sprig(i, 11, 4.6, 4, "#6CAE50", "#417E38", "#A9D888", "#8A6A4A")


def tomillo(i):
    sprig(i, 6.4, 2.3, 7, "#8FAE78", "#5F8255", "#C2D8AE", "#8A6A4A")


def ciboulette(i):
    for k in range(11):
        t = k - 5
        top = 5 + abs(t) * 1.7 + (k % 3) * 2
        c = ("#3F8A3A", "#5FAE4C", "#83C95F")[k % 3]
        i.path(
            f"M{n(32 + t * 1.3)} 61Q{n(32 + t * 1.6)} 34 {n(32 + t * 4.6)} {n(top)}",
            stroke=c,
            w=2.7,
        )
    i.path("M23 47Q32 51 41 47", stroke="#E9D9A6", w=3.6)


def hinojo(i):
    for a in (-30, -8, 14, 34):
        r = math.radians(a)
        x, y = 32 + math.sin(r) * 30, 38 - math.cos(r) * 30
        i.stem(f"M32 38L{n(x)} {n(y)}", 4, "#B5D98A")
        for t in (17, 22, 27, 31):
            px, py = 32 + math.sin(r) * t, 38 - math.cos(r) * t
            for s in (-40, 40):
                q = math.radians(a + s)
                i.stem(
                    f"M{n(px)} {n(py)}L{n(px + math.sin(q) * 7)} {n(py - math.cos(q) * 7)}",
                    1.3,
                    "#5FA84A",
                )
    i.path(
        "M22 32Q32 36 42 32Q54 44 47 55Q40 62 32 61Q24 62 17 55Q10 44 22 32Z",
        i.grad("#FFFFFF", "#E8F1D6", "#A9C490"),
    )
    i.path(
        "M32 36Q24 46 27 60M32 36Q40 46 37 60M24 34Q14 46 20 57M40 34Q50 46 44 57",
        stroke="#93B277",
        w=1.4,
    )


# art_key of the catalog plant -> drawing
ICONS = {
    "beta-vulgaris-var-cicla": acelga,
    "allium-sativum": ajo,
    "capsicum-baccatum": aji,
    "ocimum-basilicum": albahaca,
    "pisum-sativum": arveja,
    "vaccinium-corymbosum": arandano,
    "solanum-melongena": berenjena,
    "allium-cepa": cebolla,
    "phaseolus-vulgaris": chaucha,
    "allium-schoenoprasum": ciboulette,
    "prunus-domestica": ciruelo,
    "prunus-armeniaca": damasco,
    "prunus-persica": durazno,
    "spinacia-oleracea": espinaca,
    "fragaria-x-ananassa": frutilla,
    "punica-granatum": granado,
    "ficus-carica": higuera,
    "foeniculum-vulgare": hinojo,
    "lactuca-sativa": lechuga,
    "zea-mays": maiz,
    "cydonia-oblonga": membrillo,
    "capsicum-annuum": morron,
    "juglans-regia": nogal,
    "olea-europaea": olivo,
    "origanum-vulgare": oregano,
    "solanum-tuberosum": papa,
    "cucumis-sativus": pepino,
    "petroselinum-crispum": perejil,
    "raphanus-sativus": rabanito,
    "beta-vulgaris": remolacha,
    "eruca-vesicaria": rucula,
    "solanum-lycopersicum": tomate,
    "thymus-vulgaris": tomillo,
    "opuntia-ficus-indica": tuna,
    "vitis-vinifera": vid,
    "daucus-carota": zanahoria,
    "cucurbita-pepo": zapallito,
    "cucurbita-maxima": zapallo,
}


def render(key):
    icon = Icon()
    ICONS[key](icon)
    return icon.svg()


def main():
    OUT.mkdir(exist_ok=True)
    for key in ICONS:
        (OUT / f"{key}.svg").write_text(render(key), encoding="utf-8", newline="\n")
    print(f"{len(ICONS)} icons in {OUT}")


if __name__ == "__main__":
    main()
