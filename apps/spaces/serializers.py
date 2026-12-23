"""JSON payloads for the sandbox client.

Field names mirror the prototype (`w`, `l`, `sx`, `sy`, `h`, `pot`, `uid`,
`x`, `y`, `a`/`b`/`sev`/`type`/`conf`/`text`/`fix` on issues) so
`static/js/sandbox.js` stays close to the prototype's rendering code.
SVG art strings are generated server-side by saphi_art — inner markup the
client nests in a <svg viewBox="0 0 120 150">.
"""

import hashlib
import json
from functools import lru_cache

from django.db.models import prefetch_related_objects
from django.urls import reverse
from django.utils import timezone

from apps.catalog.glosslink import GlossLinker
from apps.catalog.models import Plant
from saphi_art import (
    get_species,
    plant_inner_svg,
    plant_svg,
    root_frag,
)
from saphi_art.descriptors import STAGE_LABELS, STAGES
from saphi_art.icon import plant_icon, produce_keys, side_box
from saphi_art.render import H as ART_H
from saphi_art.render import W as ART_W

from .engine import compute_issues, stats_dict, sun_dict, sun_hours_dict, to_rules_space
from .growth import current_stage, growth_outlook, is_ready, next_stage_due, size_now
from .models import GroundZone, HarvestEntry, Placement, ShadeObject, Space


def space_dict(space: Space) -> dict:
    return {
        "id": space.pk,
        "name": space.name,
        "kind": space.kind,
        "w": space.width_cm,
        "l": space.length_cm,
        "depth": space.depth_cm,
        "cell": space.cell_size_cm,
        "orientation_deg": space.orientation_deg,
        "irrigation": space.irrigation,
        "season": space.season,
        "soil_ph": float(space.soil_ph) if space.soil_ph is not None else None,
    }


def _drawings(key: str) -> dict:
    """What the client draws a species with: `marker` stands in the roots view
    and, cropped to `icon.box`, on the plan. A crop's icon is its produce."""
    icon = {"box": side_box(key)}
    if key in produce_keys():
        icon = dict(zip(("box", "svg"), plant_icon(key), strict=True))
    return {"marker": plant_inner_svg(key, "fruto"), "icon": icon}


def plant_dict(plant, *, marker: bool = True) -> dict:
    """Catalog entry for the client; `marker` is the mature-stage drawing."""
    d = {
        "slug": plant.slug,
        "name": plant.name,
        "sci": plant.scientific_name,
        "g": plant.g,
        "kind": plant.kind,
        "family": plant.family,
        "h": plant.height_cm_max,
        "sx": plant.spread_x_cm_max,
        "sy": plant.spread_y_cm_max,
        "spacing": plant.spacing_cm,
        "sun": plant.sun,
        "water": plant.water,
        "ph": [float(plant.ph_min), float(plant.ph_max)],
        "life": plant.get_lifecycle_display(),
        "days": (
            [plant.days_to_harvest_min, plant.days_to_harvest_max]
            if plant.days_to_harvest_min
            else None
        ),
        "count": plant.default_count,
        "rarity": plant.rarity,
        "color": plant.color,
        "native": plant.native,
        "invasive": plant.invasive,
        "invasive_ar": plant.invasive_ar,
        "pollinator": plant.pollinator,
        "root_depth_cm": plant.root_depth_cm_max,
        "root_spread_cm": plant.root_spread_cm_max,
        "art_key": plant.art_key,
        "art_viewbox": [ART_W, ART_H],
    }
    if marker:
        d |= _drawings(plant.art_key)
    return d


def shade_dict(sh: ShadeObject) -> dict:
    return {
        "id": sh.pk,
        "kind": sh.kind,
        "x": sh.x_cm,
        "y": sh.y_cm,
        "w": sh.width_cm,
        "l": sh.length_cm,
        "h": sh.height_cm,
        "from": sh.from_hour,
        "to": sh.to_hour,
        "pct": sh.blocks_pct,
    }


def zone_dict(z: GroundZone) -> dict:
    return {
        "id": z.pk,
        "kind": z.kind,
        "x": z.x_cm,
        "y": z.y_cm,
        "w": z.width_cm,
        "l": z.length_cm,
        "round": z.round,
    }


def placement_dict(pl: Placement, *, today=None) -> dict:
    stage = current_stage(pl, today)
    d = {
        "uid": pl.pk,
        "pid": pl.plant.slug,
        "x": pl.x_cm,
        "y": pl.y_cm,
        "sx": pl.sx,
        "sy": pl.sy,
        "h": pl.h,
        "pot": pl.pot_diameter_cm,
        "pot_shape": pl.pot_shape,  # "" = by its proportions
        "count": pl.count if pl.count is not None else pl.plant.default_count,
        "planted": pl.planted_at.isoformat() if pl.planted_at else None,
        "stage": stage,
        "stage_own": pl.stage or None,  # set by the owner, None = estimated
        # demo-v5: share of the way to the adult footprint (0-1) for a dated,
        # still-growing plant, so the plan draws the size it has today
        "grow": size_now(pl, today),
        "ready": is_ready(pl, today),
    }
    # the catalog brings the grown plant; a younger one brings its own drawing
    key = pl.plant.art_key
    if stage != "fruto" and key not in produce_keys():
        d["icon"] = dict(zip(("box", "svg"), plant_icon(key, stage), strict=True))
    return d


@lru_cache(maxsize=8)
def _marker_set(entries: tuple[tuple[str, str], ...]) -> tuple[str, str]:
    body = json.dumps(
        {slug: _drawings(key) for slug, key in entries},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return body, hashlib.sha256(body.encode()).hexdigest()[:12]


def marker_set(kind: str, plants=None) -> tuple[str, str]:
    """(JSON body, version) of every drawing a space of `kind` can place.

    The art is procedural and fixed per deploy, so the body is built once
    per catalog shape; the version changes whenever a drawing does, which
    lets the URL be cached for a year (S6: the page no longer embeds it).
    """
    plants = plants if plants is not None else Plant.objects.filter(kind=kind)
    return _marker_set(tuple(sorted((p.slug, p.art_key) for p in plants)))


def space_state(space: Space) -> dict:
    """Full sandbox state: embedded in the page and re-fetched on changes."""
    # One placements query (plants joined) feeds the engine, the issues and
    # the stats — without it each pass re-fetches and N+1s on plant.
    placements = space.placements.select_related("plant")
    prefetch_related_objects([space], "shades", "zones")  # engine + payload share one read
    rs = to_rules_space(space, placements)
    issues = compute_issues(space, rs)
    today = timezone.localdate()
    catalog = list(Plant.objects.filter(kind=space.kind))
    placed = {pl.plant.slug for pl in placements}
    return {
        "space": space_dict(space),
        "sun": sun_dict(space, rs),
        # Drawings inline only for species on the plan; the rest load after
        # the page from markers_url (S6: they were most of the page weight).
        "catalog": [plant_dict(p, marker=p.slug in placed) for p in catalog],
        "markers_url": reverse("api-markers", args=[space.kind])
        + f"?v={marker_set(space.kind, catalog)[1]}",
        "plants": [placement_dict(pl, today=today) for pl in placements],
        "issues": issues,
        "stats": stats_dict(space, issues, rs),
        "shades": [shade_dict(sh) for sh in space.shades.all()],
        "zones": [zone_dict(z) for z in space.zones.all()],
        "sun_hours": sun_hours_dict(rs),
    }


def sheet_payload(pl: Placement) -> dict:
    """Plant sheet extras: the four stages as pictures, the reminder, labels.

    `facts_html` carries the sheet's key facts with glossary terms linked
    (one GlossLinker for the sheet, like the `gloss` tag does per page).
    It lives only here — not on `plant_dict`, which is also embedded in
    the sandbox catalog rows.
    """
    key = pl.plant.art_key
    stage = current_stage(pl)
    species = get_species(key)
    labels = {s: STAGE_LABELS[s] if s != "fruto" else species.final_stage_label for s in STAGES}
    due = next_stage_due(pl)
    plant = plant_dict(pl.plant, marker=False)
    linker = GlossLinker()
    # demo-v5 (S5 fix 5): toxicity reaches the plan, not only the catalog
    plant["toxic_label"] = str(pl.plant.toxic_label)
    plant["toxicity_note"] = pl.plant.toxicity_note
    outlook = growth_outlook(pl.plant, pl.planted_at)
    plant["facts_html"] = {
        "sun": str(linker.link(pl.plant.get_sun_display())),
        "ph": str(linker.link("pH")),
        "life": str(linker.link(plant["life"])),
    }
    return {
        "placement": placement_dict(pl),
        "plant": plant,
        "stage": stage,
        "stage_label": labels[stage],
        # the four stages as buttons: the owner marks the one they see
        "stages": [
            {"key": s, "label": labels[s], "art": plant_svg(key, s, size=64)} for s in STAGES
        ],
        "stage_due": {"key": due, "label": labels[due]} if due else None,
        # an estimate from the sowing date; the owner's own mark replaces it
        "growth": outlook["label"] if outlook and not pl.stage else None,
        # Latest first (model Meta ordering); only meaningful in harvest
        # spaces, where the sheet shows the log.
        "harvests": [harvest_dict(e) for e in pl.harvests.all()],
    }


def harvest_dict(entry: HarvestEntry) -> dict:
    """One log row for the sheet and the timeline dots."""
    return {
        "id": entry.pk,
        "date": entry.date.isoformat(),
        "amount": float(entry.amount) if entry.amount is not None else None,
        "unit": entry.unit,
        "unit_label": entry.get_unit_display(),
        "note": entry.note,
    }


def roots_payload(space: Space) -> dict:
    """Root fragments for the cross-section, scaled to catalog centimeters.

    Each item carries the drawn metrics so the client can do
    translate(x soilY) scale(catSpread/(2*spreadPx) catDepth/depthPx)
    translate(-cx -soilY) — an approximation, flagged as such in the UI.
    """
    items = []
    for pl in space.placements.select_related("plant"):
        stage = current_stage(pl)
        frag = root_frag(pl.plant.art_key, stage, color=pl.plant.color)
        items.append(
            {
                "uid": pl.pk,
                "pid": pl.plant.slug,
                "name": pl.plant.name,
                "x": pl.x_cm,
                "pot": pl.pot_diameter_cm,
                "root_depth_cm": pl.plant.root_depth_cm_max or 40,
                "root_spread_cm": pl.plant.root_spread_cm_max or 40,
                "root_type": pl.plant.get_root_type_display(),
                "root_kind": pl.plant.root_type,  # drawing style (S4)
                "frag": frag,
                "color": pl.plant.color,
                "h": pl.h,
            }
        )
    return {"space": space_dict(space), "items": items}
