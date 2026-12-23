"""Bridge between the ORM and the pure rule engine.

`apps.spaces` owns the persistence; `saphi_rules` owns the checks. This
module converts Space/Placement rows into the engine's frozen dataclasses
and back into JSON-ready dicts (`a`/`b`/`sev`/`type`/`conf`/`text`/`fix`
are named exactly like the prototype's issue objects so `sandbox.js` can
reuse its rendering).
"""

import math

from django.utils import timezone

import saphi_rules as rules
from apps.catalog.glosslink import GlossLinker
from apps.catalog.rules_adapter import all_pair_specs, plant_spec
from apps.weather.services import zone_latitude

from .models import GroundZone, Placement, ShadeObject, Space

# Likely soil pH in Mendoza (see models.MENDOZA_SOIL_PH) — duplicated here so
# issue parity with the prototype is explicit in one place.


def to_rules_placement(pl: Placement) -> rules.Placement:
    return rules.Placement(
        id=str(pl.pk),
        plant=plant_spec(pl.plant),
        x_cm=pl.x_cm,
        y_cm=pl.y_cm,
        spread_x_cm=pl.spread_x_cm,
        spread_y_cm=pl.spread_y_cm,
        height_cm=pl.height_cm,
        pot_diameter_cm=pl.pot_diameter_cm,
        count=pl.count,
        planted_at=pl.planted_at,
    )


def to_rules_obstacle(sh: ShadeObject) -> rules.Obstacle:
    return rules.Obstacle(
        id=str(sh.pk),
        kind=sh.kind,
        x_cm=sh.x_cm,
        y_cm=sh.y_cm,
        width_cm=sh.width_cm,
        length_cm=sh.length_cm,
        from_hour=sh.from_hour,
        to_hour=sh.to_hour,
        blocks_pct=sh.blocks_pct,
        height_cm=sh.height_cm or 0,
    )


def to_rules_zone(z: GroundZone) -> rules.Zone:
    return rules.Zone(
        id=str(z.pk),
        kind=z.kind,
        x_cm=z.x_cm,
        y_cm=z.y_cm,
        width_cm=z.width_cm,
        length_cm=z.length_cm,
        round=z.round,
    )


def to_rules_space(space: Space, placements=None) -> rules.Space:
    # select_related: every consumer reads pl.plant, so fetching placements
    # without the join costs one lazy query per row (N+1). Callers that
    # already hold placement rows can pass them in to skip the query.
    if placements is None:
        placements = space.placements.select_related("plant")
    # .all() reuses a prefetch_related("shades", "zones") cache when there is one
    return rules.Space(
        width_cm=space.width_cm,
        length_cm=space.length_cm,
        placements=tuple(to_rules_placement(p) for p in placements),
        cell_size_cm=space.cell_size_cm,
        depth_cm=space.depth_cm,
        orientation_deg=space.orientation_deg,
        season=space.season,
        soil_ph=float(space.soil_ph) if space.soil_ph is not None else None,
        name=space.name,
        kind=space.kind,
        today=timezone.localdate(),
        obstacles=tuple(to_rules_obstacle(sh) for sh in space.shades.all()),
        zones=tuple(to_rules_zone(z) for z in space.zones.all()),
        **_latitude_kw(space),
    )


def _latitude_kw(space: Space) -> dict:
    """Pass the zone latitude only when it differs from the engine default."""
    zone = getattr(getattr(space, "user", None), "zone", None)
    latitude = zone_latitude(zone)
    return {"latitude": latitude} if latitude is not None else {}


def issue_dict(it: rules.Issue, linker: GlossLinker | None = None) -> dict:
    """Prototype field names, so the JS renderer matches `computeIssues`.

    `text_html` is the same message with glossary terms linked — safe
    HTML (escaped + anchors) for `issueHTML` in sandbox.js. Pass a shared
    linker so a term links only on its first occurrence across a space's
    issues; standalone calls link per message.
    """
    linker = linker if linker is not None else GlossLinker()
    return {
        "a": int(it.placement_ids[0]),
        "b": int(it.placement_ids[1]),
        "sev": it.severity,
        "type": it.type_label,
        "conf": it.confidence,
        "text": it.message,
        "text_html": str(linker.link(it.message)),
        "fix": int(it.fix) if it.fix is not None else None,
        "kind": it.kind,
    }


def issue_objects(
    space: Space, *, placements=None, pairs: list[rules.PairSpec] | None = None
) -> list[rules.Issue]:
    """Raw engine issues for a space — no dict conversion or glossary links.

    For callers that only inspect severity/ids (e.g. gamification's clean
    spaces) so they never pay the GlossLinker query.
    """
    rs = to_rules_space(space, placements)
    return rules.compute_issues(rs, pairs if pairs is not None else all_pair_specs())


def compute_issues(
    space: Space,
    rs: rules.Space | None = None,
    *,
    linker: GlossLinker | None = None,
    pairs: list[rules.PairSpec] | None = None,
) -> list[dict]:
    # One GlossLinker per call: a term links only on its first occurrence
    # across the whole issues list — they all render on the same page.
    # Batch callers that never show text_html may pass one linker and one
    # pair list for every space (one query each instead of one per space).
    linker = linker if linker is not None else GlossLinker()
    rs = rs if rs is not None else to_rules_space(space)
    pairs = pairs if pairs is not None else all_pair_specs()
    return [issue_dict(i, linker) for i in rules.compute_issues(rs, pairs)]


def stats_dict(
    space: Space, issues: list[dict] | None = None, rs: rules.Space | None = None
) -> dict:
    rs = rs if rs is not None else to_rules_space(space)
    issues = issues if issues is not None else compute_issues(space, rs)
    fs = rules.free_soil(rs)
    water = [p.plant.water for p in rs.placements]
    return {
        "free_soil_pct": fs.pct,
        "free_soil_m2": fs.area_m2,
        "problem_count": sum(1 for i in issues if i["sev"] != "good"),
        "water_avg": round(sum(water) / len(water), 1) if water else None,
    }


def find_free_spot(space: Space, spread_x_cm: float, spread_y_cm: float) -> rules.FreeSpot:
    return rules.find_free_spot(to_rules_space(space), spread_x_cm, spread_y_cm)


def sun_dict(space: Space, rs: rules.Space | None = None) -> dict:
    """Sun inputs for the shadow layer (client computes shadow lengths)."""
    rs = rs if rs is not None else to_rules_space(space)
    elev = rules.noon_elevation(rs)
    return {
        "noon_elevation_deg": elev,
        "tan_elevation": math.tan(math.radians(elev)),
        "hemisphere": rules.hemisphere(rs),
        "season": space.season,
        "season_label": rules.season_label(rs),
        "orientation_deg": space.orientation_deg,
        # the client needs these two to aim shadows by hour: effective
        # latitude (user's or hemisphere default) and the season's
        # day-of-year for the declination estimate
        "latitude": rules.effective_latitude(rs),
        "day_of_year": rules.season_date(rs).timetuple().tm_yday,
        # local clock: the sun-path scrubber runs sunrise -> sunset
        "solar_noon_h": rs.solar_noon_h,
        **_sun_times(rs),
    }


def _sun_times(rs: rules.Space) -> dict:
    times = rules.sun_times(rs)
    if times is None:  # polar day or night: keep a plain daytime span
        return {"sunrise_h": 6.0, "sunset_h": 20.0}
    return {"sunrise_h": round(times[0], 2), "sunset_h": round(times[1], 2)}


def sun_hours_dict(rs: rules.Space) -> dict:
    """Per-placement sun under hand-drawn shade, keyed by placement pk.

    Empty when the space has no shade objects: the plan then assumes open
    sky, and the client shows no hours it cannot back up.
    """
    if not rs.obstacles:
        return {}
    out = {}
    for p in rs.placements:
        sh = rules.sun_hours_at(rs, p.x_cm, p.y_cm)
        need_min, need_ideal = rules.sun_needs(p.plant)
        out[p.id] = {
            "start": sh.start,
            "end": sh.end,
            "light": list(sh.light),
            "direct": sh.direct,
            "under_cloth": sh.under_cloth,
            "effective": sh.effective,
            "min": need_min,
            "ideal": need_ideal,
            "covered": bool(sh.covered_by),
            # per hour, the solid shade (pk) whose shadow sits on the plant
            "by": [int(b) if b is not None else None for b in sh.blocker],
        }
    return out
