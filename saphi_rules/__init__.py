"""saphi_rules: pure-Python port of the prototype's sandbox rule engine.

No Django imports, no I/O — the sandbox views, the catalog adapter and the
tests all drive the same functions. See docs/rules-engine.md for the rule
list and the mapping to `prototype/saphi-prototype.html`.

Public API:
    compute_issues(space, relations) -> list[Issue]
    free_soil(space) -> FreeSoil
    find_free_spot(space, spread_x_cm, spread_y_cm) -> FreeSpot
    gap_between(a, b) / r_at(...) / snap / clamp
    noon_elevation(space) / shadow_len(h, space) / season_label(space)
    hemisphere(space) / effective_latitude(space) / season_date(space)
    daylight_window(space) / is_summer(space) / sun_needs(plant)
    sun_hours_at(space, x, y) -> SunHours   (hand-drawn shade, S7)
    solar_position / sun_position / shadow_vector / in_shadow / sun_times
                                            (shade that moves with the sun, S7b)
"""

from saphi_rules.geometry import (
    clamp,
    find_free_spot,
    free_soil,
    gap_between,
    gap_between_ax,
    is_soil,
    r_at,
    snap,
    terrain_area_m2,
    terrain_outline,
    zone_at,
)
from saphi_rules.issues import compute_issues
from saphi_rules.sun import (
    daylight_window,
    effective_latitude,
    hemisphere,
    in_shadow,
    is_summer,
    noon_elevation,
    season_date,
    season_label,
    shadow_len,
    shadow_vector,
    solar_position,
    sun_hours_at,
    sun_needs,
    sun_position,
    sun_times,
)
from saphi_rules.types import (
    CONF_DOCUMENTED,
    CONF_ESTIMATED,
    CONF_MEASURED,
    CONF_TRADITIONAL,
    MENDOZA_LATITUDE,
    MENDOZA_SOLAR_NOON_H,
    OBSTACLE_KINDS,
    SEASON_SUMMER,
    SEASON_TODAY,
    SEASON_WINTER,
    SEVERITY_CRIT,
    SEVERITY_GOOD,
    SEVERITY_WARN,
    SOLID_KINDS,
    ZONE_KINDS,
    Footprint,
    FreeSoil,
    FreeSpot,
    Issue,
    Obstacle,
    PairSpec,
    Placement,
    PlantSpec,
    Space,
    SunHours,
    Zone,
)

__all__ = [
    "CONF_DOCUMENTED",
    "CONF_ESTIMATED",
    "CONF_MEASURED",
    "CONF_TRADITIONAL",
    "MENDOZA_LATITUDE",
    "MENDOZA_SOLAR_NOON_H",
    "OBSTACLE_KINDS",
    "SEASON_SUMMER",
    "SEASON_TODAY",
    "SEASON_WINTER",
    "SEVERITY_CRIT",
    "SEVERITY_GOOD",
    "SEVERITY_WARN",
    "SOLID_KINDS",
    "ZONE_KINDS",
    "Footprint",
    "FreeSoil",
    "FreeSpot",
    "Issue",
    "Obstacle",
    "PairSpec",
    "Placement",
    "PlantSpec",
    "Space",
    "SunHours",
    "Zone",
    "clamp",
    "compute_issues",
    "daylight_window",
    "effective_latitude",
    "find_free_spot",
    "free_soil",
    "gap_between",
    "gap_between_ax",
    "hemisphere",
    "in_shadow",
    "is_soil",
    "is_summer",
    "noon_elevation",
    "r_at",
    "season_date",
    "season_label",
    "shadow_len",
    "shadow_vector",
    "solar_position",
    "snap",
    "sun_hours_at",
    "sun_needs",
    "sun_position",
    "sun_times",
    "terrain_area_m2",
    "terrain_outline",
    "zone_at",
]
