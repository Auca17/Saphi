"""Generate the PWA icons committed under static/icons/.

Draws the Saphi leaf mark (same path as the prototype's i-leaf symbol) on a
forest tile. Run once when the brand changes:

    uv run python scripts/generate_pwa_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "static" / "icons"

FOREST = (31, 74, 52, 255)  # --forest
PAPER = (244, 248, 243, 255)  # --forest-ink
DAY_PAPER = (248, 250, 246)  # --paper
NIGHT_PAPER = (11, 19, 16)  # --paper under prefers-color-scheme: dark

# i-leaf outline: two cubic segments, from prototype/saphi-prototype.html.
LEAF_SEGMENTS = [
    ((5, 19.5), (5, 11), (10, 5), (19.5, 4.5)),
    ((19.5, 4.5), (19.5, 14), (14, 19), (5, 19.5)),
]
VEIN = ((5, 19.5), (13.5, 11))
VIEWBOX = 24.0

# iOS launch images need an exact device-pixel match. Portrait only —
# the app is designed portrait-first for a phone held in one hand.
SPLASH_SIZES = [
    (750, 1334),  # iPhone SE / 8 (@2x, 375x667)
    (1125, 2436),  # iPhone X/XS/11 Pro (@3x, 375x812)
    (1170, 2532),  # iPhone 12/13/14 (@3x, 390x844)
    (1179, 2556),  # iPhone 14 Pro/15/16 (@3x, 393x852)
    (1242, 2688),  # iPhone XS Max/11 Pro Max (@3x, 414x896)
    (1284, 2778),  # iPhone 12/13/14 Pro Max (@3x, 428x926)
    (1290, 2796),  # iPhone 15/16 Plus + Pro Max (@3x, 430x932)
    (1536, 2048),  # iPad 9.7 / mini (@2x, 768x1024)
    (1668, 2388),  # iPad Pro 11 / Air (@2x, 834x1194)
    (2048, 2732),  # iPad Pro 12.9 (@2x, 1024x1366)
]


def cubic(p0, p1, p2, p3, t):
    mt = 1 - t
    return (
        mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
        mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1],
    )


def leaf_polygon(steps=48):
    points = []
    for seg in LEAF_SEGMENTS:
        points += [cubic(*seg, i / steps) for i in range(steps)]
    points.append(LEAF_SEGMENTS[-1][3])
    return points


def render(size, leaf_scale, rounded=False):
    ss = 4  # supersample for smooth edges
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    radius = size * ss * (0.22 if rounded else 0)
    draw.rounded_rectangle([0, 0, size * ss, size * ss], radius=radius, fill=FOREST)

    margin = (size * ss) * (1 - leaf_scale) / 2
    span = size * ss * leaf_scale

    def pt(x, y):
        return (margin + x / VIEWBOX * span, margin + y / VIEWBOX * span)

    draw.polygon([pt(x, y) for x, y in leaf_polygon()], fill=PAPER)
    draw.line([pt(*VEIN[0]), pt(*VEIN[1])], fill=FOREST, width=max(2, int(size * ss * 0.012)))

    return img.resize((size, size), Image.LANCZOS)


def render_monochrome(size):
    """Android themed icon: the OS tints the alpha channel, so the mark
    is opaque on a fully transparent canvas (color itself is ignored)."""
    ss = 4
    img = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = size * ss * 0.21  # inside the 80% safe zone
    span = size * ss - margin * 2

    def pt(x, y):
        return (margin + x / VIEWBOX * span, margin + y / VIEWBOX * span)

    draw.polygon([pt(x, y) for x, y in leaf_polygon()], fill=(255, 255, 255, 255))
    # Punch the vein out as transparent — the themed tint then reads as a
    # leaf, not a blob. ImageDraw replaces pixels, so alpha 0 erases.
    draw.line(
        [pt(*VEIN[0]), pt(*VEIN[1])], fill=(0, 0, 0, 0), width=max(2, int(size * ss * 0.014))
    )
    return img.resize((size, size), Image.LANCZOS)


def render_splash(width, height, dark=False):
    """iOS launch image: the app-icon badge centered on the scheme's paper,
    like the splash Apple draws between tap and first frame."""
    img = Image.new("RGB", (width, height), NIGHT_PAPER if dark else DAY_PAPER)
    side = int(min(width, height) * 0.24)
    badge = render(side, leaf_scale=0.60, rounded=True)
    img.paste(badge, ((width - side) // 2, (height - side) // 2), badge)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    render(192, leaf_scale=0.72, rounded=True).save(OUT / "icon-192.png")
    render(512, leaf_scale=0.72, rounded=True).save(OUT / "icon-512.png")
    # Maskable: full-bleed square, mark inside the 80% safe zone.
    render(512, leaf_scale=0.58, rounded=False).save(OUT / "icon-maskable-512.png")
    # Android themed icon and the iOS home-screen tile (iOS masks it
    # itself — the file is a full-bleed square, no transparency).
    render_monochrome(512).save(OUT / "icon-monochrome-512.png")
    render(180, leaf_scale=0.62, rounded=False).save(OUT / "apple-touch-icon-180.png")
    # Tiny mark for transactional emails (attached as a CID image).
    render(96, leaf_scale=0.72, rounded=True).save(OUT / "email-leaf.png")
    # iOS launch images, light + dark.
    for w, h in SPLASH_SIZES:
        render_splash(w, h).save(OUT / f"splash-{w}x{h}-light.png")
        render_splash(w, h, dark=True).save(OUT / f"splash-{w}x{h}-dark.png")
    for path in sorted(OUT.iterdir()):
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
