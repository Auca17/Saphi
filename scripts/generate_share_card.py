"""Generate the link-preview card committed as static/icons/share-card.png.

WhatsApp, Telegram, X and search engines show it when someone shares a
Saphi link (og:image). 1200x630 is the Open Graph large-image size. Reuses
the leaf badge from the PWA icons and the brand fonts. Run when the brand
or the tagline changes:

    uv run python scripts/generate_share_card.py
"""

from pathlib import Path

from generate_pwa_icons import FOREST, OUT, PAPER, render
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "static" / "fonts"
WIDTH, HEIGHT = 1200, 630
MUTED = (196, 216, 202)  # PAPER softened over FOREST for the secondary line

TITLE = "Saphi"
TAGLINE = "Tu jardín o huerta en Mendoza,"
TAGLINE_2 = "sin que tus plantas se peleen."
FOOTNOTE = "Sol, sombra y raíces, antes de plantar."


def render_share_card() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), FOREST[:3])
    draw = ImageDraw.Draw(img)

    badge_side = 300
    badge = render(badge_side, leaf_scale=0.62, rounded=True)
    # The badge is forest-on-forest; a paper ring makes it read as a tile.
    ring = Image.new("RGBA", (badge_side + 12, badge_side + 12), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle(
        [0, 0, badge_side + 11, badge_side + 11], radius=int(badge_side * 0.24), fill=PAPER
    )
    left, top = 96, (HEIGHT - badge_side) // 2
    img.paste(ring, (left - 6, top - 6), ring)
    img.paste(badge, (left, top), badge)

    title_font = ImageFont.truetype(str(FONTS / "bricolage-grotesque-650-latin.woff2"), 132)
    body_font = ImageFont.truetype(str(FONTS / "figtree-600-latin.woff2"), 46)
    note_font = ImageFont.truetype(str(FONTS / "figtree-600-latin.woff2"), 34)

    x = left + badge_side + 72
    draw.text((x, 150), TITLE, font=title_font, fill=PAPER[:3])
    draw.text((x, 320), TAGLINE, font=body_font, fill=PAPER[:3])
    draw.text((x, 376), TAGLINE_2, font=body_font, fill=PAPER[:3])
    draw.text((x, 466), FOOTNOTE, font=note_font, fill=MUTED)
    return img


def main():
    path = OUT / "share-card.png"
    render_share_card().save(path, optimize=True)
    print(f"wrote {path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
