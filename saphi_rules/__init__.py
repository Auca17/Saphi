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
"""

from saphi_rules.geometry import (
    clamp,
    find_free_spot,
    free_soil,
    gap_between,
    gap_between_ax,
    r_at,
    snap,
)
from saphi_rules.issues import compute_issues
from saphi_rules.sun import (
    effective_latitude,
    hemisphere,
    noon_elevation,
    season_date,
    season_label,
    shadow_len,
)
from saphi_rules.types import (
    CONF_DOCUMENTED,
    CONF_ESTIMATED,
    CONF_MEASURED,
    CONF_TRADITIONAL,
    MENDOZA_LATITUDE,
    SEASON_SUMMER,
    SEASON_TODAY,
    SEASON_WINTER,
    SEVERITY_CRIT,
    SEVERITY_GOOD,
    SEVERITY_WARN,
    Footprint,
    FreeSoil,
    FreeSpot,
    Issue,
    PairSpec,
    Placement,
    PlantSpec,
    Space,
)

__all__ = [
    "CONF_DOCUMENTED",
    "CONF_ESTIMATED",
    "CONF_MEASURED",
    "CONF_TRADITIONAL",
    "MENDOZA_LATITUDE",
    "SEASON_SUMMER",
    "SEASON_TODAY",
    "SEASON_WINTER",
    "SEVERITY_CRIT",
    "SEVERITY_GOOD",
    "SEVERITY_WARN",
    "Footprint",
    "FreeSoil",
    "FreeSpot",
    "Issue",
    "PairSpec",
    "Placement",
    "PlantSpec",
    "Space",
    "clamp",
    "compute_issues",
    "effective_latitude",
    "find_free_spot",
    "free_soil",
    "gap_between",
    "gap_between_ax",
    "hemisphere",
    "noon_elevation",
    "r_at",
    "season_date",
    "season_label",
    "shadow_len",
    "snap",
]
