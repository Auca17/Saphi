"""The postal: a 1080×1350 server-rendered SVG card of a shared space.

Layout: brand header, space title + subtitle, the to-scale plan (species
art, up to 8 labels), stat chips and the footer — "Hecho con Saphi ·
saphi.app" plus the nursery credit when the owner came from a nursery QR.
The app fonts are embedded as woff2 data URIs so the file looks the same
in WhatsApp, the gallery and the PNG rasterizer.
"""

import base64

from django.conf import settings

from .render import POSTAL_PALETTE, plan_markup, plan_viewbox
from .xmlsafe import attr as xml_attr
from .xmlsafe import text as xml_text

W, H = 1080, 1350
MARGIN = 56
MAX_LABELS = 8

_FONTS = {
    "Figtree": "figtree-600-latin.woff2",
    "Bricolage Grotesque": "bricolage-grotesque-650-latin.woff2",
    "IBM Plex Mono": "ibm-plex-mono-500-latin.woff2",
}

# Species art strokes reference app CSS variables; a standalone SVG has no
# stylesheet to resolve them, so the postal substitutes literal values.
_VAR_MAP = {
    "var(--forest)": "#1F4A34",
    "var(--soil)": "#7B5236",
    "var(--bed-edge)": "rgba(123,82,54,.28)",
    "var(--bed-line)": "rgba(123,82,54,.10)",
    "var(--bed)": "#F1E9DE",
    "var(--pot)": "#B4643E",
    "var(--pot-soil)": "rgba(92,62,44,.30)",
    "var(--paper)": "#F8FAF6",
    "var(--grass)": "#A8C78A",
    "var(--grass-2)": "#8FB26F",
    "var(--dirt)": "#D3B492",
    "var(--dirt-2)": "#B9946C",
    "var(--brick)": "#B5613F",
    "var(--mortar)": "#E6D3BF",
    "var(--post)": "#EFE7DA",
    "var(--water)": "#6FBAD3",
    "var(--water-2)": "#D6F0F7",
    "var(--paving)": "#D8D3C6",
    "var(--paving-2)": "#A9A392",
    "var(--roof)": "#C27A5C",
    "var(--roof-2)": "#8F4E35",
    "var(--ink)": "#1B2620",
}

LEAF_ICON = (
    '<path d="M5 19.5C5 11 10 5 19.5 4.5 19.5 14 14 19 5 19.5z" '
    'fill="none" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M5 19.5 13.5 11" fill="none" stroke-width="1.75" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
)


def _embedded_fonts() -> str:
    """@font-face rules with the app's woff2 files inlined as data URIs."""
    faces = []
    for family, filename in _FONTS.items():
        path = settings.BASE_DIR / "static" / "fonts" / filename
        data = base64.b64encode(path.read_bytes()).decode()
        faces.append(
            f"@font-face{{font-family:'{family}';font-style:normal;"
            f"font-weight:400 800;src:url(data:font/woff2;base64,{data}) "
            f"format('woff2')}}"
        )
    return f"<style>{''.join(faces)}</style>"


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _text(x, y, size, content, *, family, fill, anchor="start", weight=None) -> str:
    w = f' font-weight="{weight}"' if weight else ""
    return (
        f'<text x="{_n(x)}" y="{_n(y)}" font-size="{_n(size)}" font-family="{family}" '
        f'fill="{fill}" text-anchor="{anchor}"{w}>{xml_text(content)}</text>'
    )


def _pill(x, y, content, *, fill, bg) -> tuple[str, float]:
    """A rounded stat chip; returns (markup, pill_width)."""
    fs, pad, h = 24, 18, 44
    w = len(content) * fs * 0.52 + 2 * pad
    s = f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{h}" rx="{h // 2}" fill="{bg}"/>'
    s += _text(x + pad, y + h / 2 + fs * 0.36, fs, content, family="Figtree", fill=fill)
    return s, w


def postal_svg(
    space,
    placements,
    *,
    stats: dict,
    owner_name: str | None = None,
    nursery_name: str | None = None,
) -> str:
    P = POSTAL_PALETTE
    s = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}" role="img" aria-label="Postal de {xml_attr(space.name)}">'
    )
    s += _embedded_fonts()

    # paper background + soft blobs (the app's ambient shapes, flattened)
    s += f'<rect width="{W}" height="{H}" fill="{P["paper"]}"/>'
    s += (
        f'<ellipse cx="{W * 0.88:.0f}" cy="120" rx="340" ry="260" '
        f'fill="#3D7A4E" opacity=".10"/>'
        f'<ellipse cx="60" cy="{H - 80}" rx="300" ry="240" '
        f'fill="#7B5236" opacity=".08"/>'
    )

    # card
    card_x, card_y = MARGIN, MARGIN
    card_w, card_h = W - 2 * MARGIN, H - 2 * MARGIN
    s += (
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="40" '
        f'fill="#FFFFFF" stroke="{P["bed_edge"]}"/>'
    )

    ix = card_x + 48  # inner left edge
    iw = card_w - 96  # inner width

    # brand row
    s += (
        f'<rect x="{ix}" y="{card_y + 40}" width="52" height="52" rx="15" '
        f'fill="{P["forest"]}"/>'
        f'<g transform="translate({ix + 14} {card_y + 54}) scale(0.92)" stroke="{P["forest_ink"]}">'
        f"{LEAF_ICON}</g>"
    )
    s += _text(
        ix + 68, card_y + 76, 34, "Saphi", family="Bricolage Grotesque", fill=P["ink"], weight="650"
    )

    # title + subtitle
    s += _text(
        ix, card_y + 160, 54, space.name, family="Bricolage Grotesque", fill=P["ink"], weight="650"
    )
    sub = space.dims_label
    if owner_name:
        sub += f" · de {owner_name}"
    s += _text(ix, card_y + 206, 26, sub, family="Figtree", fill=P["ink2"])

    # plan, scaled to fit the inner area
    plan_top, plan_h = card_y + 240, card_h - 240 - 120
    scale = min(iw / space.width_cm, plan_h / space.length_cm)
    vbx, vby, vbw, vbh = plan_viewbox(space, scale)
    fit = min(iw / vbw, plan_h / vbh)
    dw, dh = vbw * fit, vbh * fit
    dx = ix + (iw - dw) / 2
    dy = plan_top + (plan_h - dh) / 2
    inner = plan_markup(space, placements, P, scale, max_labels=MAX_LABELS)
    for var, color in _VAR_MAP.items():
        inner = inner.replace(var, color)
    s += (
        f'<svg x="{_n(dx)}" y="{_n(dy)}" width="{_n(dw)}" height="{_n(dh)}" '
        f'viewBox="{_n(vbx)} {_n(vby)} {_n(vbw)} {_n(vbh)}">{inner}</svg>'
    )

    # stat chips
    cy = card_y + card_h - 108
    m2 = f"{stats['free_soil_m2']:.1f}".replace(".", ",")
    chip1, w1 = _pill(
        ix,
        cy,
        f"Tierra libre {stats['free_soil_pct']}% · {m2} m²",
        fill=P["ink"],
        bg="#EEF3EC",
    )
    s += chip1
    n_issues = stats["problem_count"]
    if n_issues:
        label = "1 cosa para revisar" if n_issues == 1 else f"{n_issues} cosas para revisar"
        chip2, _ = _pill(ix + w1 + 12, cy, label, fill=P["warn"], bg="#F7EBD9")
    else:
        chip2, _ = _pill(ix + w1 + 12, cy, "Todo en orden", fill=P["good"], bg="#E3F0E6")
    s += chip2

    # footer
    fy = card_y + card_h - 30
    s += _text(ix, fy, 24, "Hecho con Saphi · saphi.app", family="Figtree", fill=P["ink3"])
    if nursery_name:
        s += _text(
            ix + iw,
            fy,
            24,
            f"Plantas de {nursery_name}",
            family="Figtree",
            fill=P["ink3"],
            anchor="end",
        )
    return s + "</svg>"
