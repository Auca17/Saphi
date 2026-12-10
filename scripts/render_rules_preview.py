"""Render a static preview of saphi_rules output for screenshots/docs.

Not product UI — a dev artifact that draws a seeded fixture space with the
engine's real issues (same marks the prototype makes: dashed lines, "!"
badges, pot rims) using the prototype's design tokens, light and dark.

    uv run python scripts/render_rules_preview.py [fixture] [outdir]

Defaults: fixture front_today.json -> tmp/rules-preview-{light,dark}.html.
Screenshot them at 375 px with headless Chrome, e.g.:

    chrome --headless --screenshot=docs/screenshots/m3-rules-375-light.png ^
        --window-size=375,1100 --hide-scrollbars rules-preview-light.html
"""

import json
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from saphi_rules import (  # noqa: E402
    Placement,
    PlantSpec,
    Space,
    compute_issues,
    free_soil,
)

TOKENS = {
    "light": {
        "paper": "#F8FAF6",
        "ink": "#1B2620",
        "ink2": "#4F5E54",
        "bed": "#F1E9DE",
        "bed_edge": "rgba(123,82,54,.28)",
        "bed_line": "rgba(123,82,54,.10)",
        "fill_op": ".24",
        "pot": "#B4643E",
        "pot_soil": "rgba(92,62,44,.30)",
        "warn": "#9A600E",
        "crit": "#A3402B",
        "good": "#2F7A45",
        "warn_bg": "rgba(154,96,14,.10)",
        "crit_bg": "rgba(163,64,43,.10)",
        "good_bg": "rgba(47,122,69,.10)",
        "glass": "rgba(255,255,255,.72)",
    },
    "dark": {
        "paper": "#0B1310",
        "ink": "#E6EEE8",
        "ink2": "#B3C2B8",
        "bed": "#121B16",
        "bed_edge": "rgba(169,219,187,.24)",
        "bed_line": "rgba(169,219,187,.05)",
        "fill_op": ".34",
        "pot": "rgba(214,226,218,.62)",
        "pot_soil": "rgba(214,226,218,.07)",
        "warn": "#E5AE52",
        "crit": "#EE927C",
        "good": "#82CC98",
        "warn_bg": "rgba(229,174,82,.12)",
        "crit_bg": "rgba(238,146,124,.12)",
        "good_bg": "rgba(130,204,152,.12)",
        "glass": "rgba(17,27,22,.72)",
    },
}


def load_fixture(path: Path) -> tuple[Space, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cat = json.loads(
        (path.parent / "catalog.json").read_text(encoding="utf-8"),
    )["plants"]
    plants = {
        pid: PlantSpec(
            id=pid,
            name=c["name"],
            gender=c["g"],
            sun=c["sun"],
            height_cm=c["h"],
            spread_x_cm=c["sx"],
            spread_y_cm=c["sy"],
            ph_min=c["ph"][0],
            ph_max=c["ph"][1],
            color=c["color"],
            invasive=c["invasive"],
            invasive_ar=c["invasive_ar"],
            allelopathic=c["allelopathic"],
        )
        for pid, c in cat.items()
    }
    s = data["space"]
    space = Space(
        width_cm=s["width_cm"],
        length_cm=s["length_cm"],
        cell_size_cm=s["cell_size_cm"],
        latitude=s["latitude"],
        season=s["season"],
        today=date.fromisoformat(s["today"]),
        soil_ph=s["soil_ph"],
        name=s["name"],
        placements=tuple(
            Placement(
                id=pl["id"],
                plant=plants[pl["plant"]],
                x_cm=pl["x_cm"],
                y_cm=pl["y_cm"],
                spread_x_cm=pl["spread_x_cm"],
                spread_y_cm=pl["spread_y_cm"],
                height_cm=pl["height_cm"],
                pot_diameter_cm=pl["pot_diameter_cm"],
            )
            for pl in data["placements"]
        ),
    )
    return space, data


def render(space: Space, theme: str) -> str:
    t = TOKENS[theme]
    issues = compute_issues(space)
    fs = free_soil(space)
    scale = 315 / space.width_cm
    pad = 15
    w, h = space.width_cm, space.length_cm

    flags = {}
    lines = []
    for it in issues:
        a = next(p for p in space.placements if p.id == it.placement_ids[0])
        b = next(p for p in space.placements if p.id == it.placement_ids[1])
        col = (
            t["good"]
            if it.severity == "good"
            else t["crit"]
            if it.severity == "crit"
            else t["warn"]
        )
        if a.id != b.id:
            dash = "1 4" if it.severity == "good" else "6 4"
            lines.append(
                f'<line x1="{a.x_cm}" y1="{a.y_cm}" x2="{b.x_cm}" y2="{b.y_cm}" '
                f'stroke="{col}" stroke-width="2" stroke-dasharray="{dash}" '
                'stroke-linecap="round"/>'
            )
        if it.severity != "good":
            for p in (a, b):
                flags[p.id] = "crit" if flags.get(p.id) == "crit" else it.severity

    shapes = []
    for p in sorted(space.placements, key=lambda q: -(q.sx * q.sy)):
        c = p.plant
        pot = ""
        if p.pot_diameter_cm:
            r = p.pot_diameter_cm / 2
            pot = (
                f'<circle cy="2" r="{r + 1}" fill="#000" fill-opacity=".16"/>'
                f'<circle r="{r - 1.5}" fill="{t["pot_soil"]}" '
                f'stroke="{t["pot"]}" stroke-width="3"/>'
            )
        badge = ""
        if p.id in flags:
            col = t["crit"] if flags[p.id] == "crit" else t["warn"]
            bx, by = p.sx / 2 * 0.72, -p.sy / 2 * 0.72
            badge = (
                f'<g transform="translate({bx} {by})"><circle r="9" fill="{col}" '
                f'stroke="{t["bed"]}" stroke-width="1.5"/>'
                '<text y="3.5" text-anchor="middle" font-size="11" '
                f'font-weight="700" fill="{t["paper"]}">!</text></g>'
            )
        shapes.append(
            f'<g transform="translate({p.x_cm} {p.y_cm})">{pot}'
            f'<ellipse rx="{p.sx / 2}" ry="{p.sy / 2}" fill="{c.color}" '
            f'fill-opacity="{t["fill_op"]}" stroke="{c.color}" '
            f'stroke-width="1.5"/><circle r="4" fill="{c.color}"/>{badge}</g>'
        )

    grid = "".join(
        f'<path d="M{x} 0V{h}M0 {x}H{w}" stroke="{t["bed_line"]}" stroke-width="1" fill="none"/>'
        for x in range(0, int(max(w, h)) + 1, 100)
    )
    issue_rows = "".join(
        f'<div class="issue"><b style="color:'
        f'{t["crit"] if i.severity == "crit" else t["warn"]}">'
        f'{escape(i.type_label)}</b><span class="conf">'
        f"{escape(i.confidence)}</span><p>{escape(i.message)}</p></div>"
        for i in issues
        if i.severity != "good"
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
body{{margin:0;font-size:14px;
background:{t["paper"]};color:{t["ink"]};
font-family:Figtree,Segoe UI,system-ui,sans-serif}}
.wrap{{width:375px;margin:0 auto;padding:14px 15px 24px}}
h1{{font-size:20px;margin:4px 0}}
.sub{{color:{t["ink2"]};font-size:13px;margin-bottom:10px}}
.bed{{background:{t["glass"]};border-radius:18px;padding:{pad}px;
box-shadow:0 12px 32px -14px rgba(31,74,52,.32)}}
.issue{{background:{t["glass"]};border-radius:14px;padding:10px 12px;margin-top:8px}}
.issue p{{margin:4px 0 0;color:{t["ink2"]};font-size:12.5px;line-height:1.4}}
.conf{{font-size:11px;color:{t["ink2"]};border:1px solid {t["bed_edge"]};
border-radius:99px;padding:1px 8px;margin-left:8px}}
.legend{{font-size:12px;color:{t["ink2"]};margin-top:8px}}
</style></head><body><div class="wrap">
<h1>{escape(space.name)}</h1>
<div class="sub">{w / 100:.1f} × {h / 100:.1f} m · saphi_rules output ·
suelo libre {fs.pct}%</div>
<div class="bed"><svg viewBox="-4 -4 {w + 8} {h + 8}"
width="{round(w * scale)}" height="{round(h * scale)}" role="img">
<rect x="0" y="0" width="{w}" height="{h}" rx="10" fill="{t["bed"]}"
stroke="{t["bed_edge"]}" stroke-width="1.5"/>
{grid}{"".join(lines)}{"".join(shapes)}
</svg>
<div class="legend"><span style="color:{t["warn"]}">!</span> Necesita atención ·
<span style="color:{t["good"]}">⋯</span> Buena pareja · ◯ maceta</div>
</div>
{issue_rows}
</div></body></html>"""


def main() -> None:
    fixture = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (ROOT / "saphi_rules/tests/fixtures/front_today.json")
    )
    outdir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "tmp"
    outdir.mkdir(parents=True, exist_ok=True)
    space, _ = load_fixture(fixture)
    for theme in ("light", "dark"):
        path = outdir / f"rules-preview-{theme}.html"
        path.write_text(render(space, theme), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
