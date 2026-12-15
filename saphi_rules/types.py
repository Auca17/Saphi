"""Data contract for the rule engine: frozen dataclasses, no framework imports.

These mirror the prototype's plain JS objects (`CATALOG` entries, seeded
spaces, placement objects and the issue dicts returned by `computeIssues`).
Everything is engine-side data; `apps/catalog/rules_adapter.py` does the
Django-model conversion.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from types import MappingProxyType

MENDOZA_LATITUDE = -32.89

SEASON_TODAY = "today"
SEASON_WINTER = "winter"
SEASON_SUMMER = "summer"

SEVERITY_CRIT = "crit"
SEVERITY_WARN = "warn"
SEVERITY_GOOD = "good"

CONF_MEASURED = "Medido"
CONF_DOCUMENTED = "Documentado"
CONF_TRADITIONAL = "Tradicional"
CONF_ESTIMATED = "Estimado"


@dataclass(frozen=True)
class PlantSpec:
    """A species as the rules see it (prototype `CATALOG[pid]`)."""

    id: str
    name: str
    gender: str = "f"  # "m" | "f": Spanish grammatical gender for copy
    scientific_name: str = ""
    family: str = ""
    kind: str = "garden"  # "garden" | "harvest"
    height_cm: float = 0  # default adult height (prototype `h`)
    spread_x_cm: float = 0  # default adult footprint (prototype `sx`)
    spread_y_cm: float = 0  # prototype `sy`
    spacing_cm: float = 0
    sun: str = "full"  # "full" | "partial" | "shade"
    water: int = 5  # 1-10
    ph_min: float = 6.0
    ph_max: float = 7.5
    lifecycle: str = ""
    sowing_months_south: tuple[int, ...] = ()
    days_to_harvest: tuple[int, int] | None = None
    default_count: int | None = None
    rarity: int = 1
    color: str = "#888888"
    emoji: str = ""
    traits: tuple[str, ...] = ()
    invasive: bool = False  # spreads by runners/rhizomes (prototype `invasive`)
    invasive_ar: bool = False  # invasive in Argentina (prototype `invasiveAR`)
    allelopathic: bool = False
    pollinator: bool = False
    native: bool = False
    # demo-v4, all optional so prototype-shaped specs keep their behavior.
    sun_hours_min: float | None = None  # direct sun it needs to survive
    sun_hours_ideal: float | None = None  # direct sun to grow and produce well
    # Root chemicals reach this far from the trunk (walnut); None -> the
    # prototype's flat "allelopathic within 30 cm" rule.
    allelopathy_radius_cm: float | None = None
    allelopathy_sensitive: bool = False  # held back by those root chemicals


@dataclass(frozen=True)
class Footprint:
    """Resolved placement geometry: a center point plus an adult ellipse."""

    x_cm: float
    y_cm: float
    spread_x_cm: float
    spread_y_cm: float


@dataclass(frozen=True)
class Placement:
    """A plant placed in a space (prototype `p`); sizes default to the plant's."""

    id: str
    plant: PlantSpec
    x_cm: float
    y_cm: float
    spread_x_cm: float | None = None  # None -> plant.spread_x_cm
    spread_y_cm: float | None = None
    height_cm: float | None = None
    pot_diameter_cm: float | None = None  # None/0 -> planted in the ground
    count: int | None = None  # None -> plant.default_count
    planted_at: date | None = None

    @property
    def sx(self) -> float:
        return self.plant.spread_x_cm if self.spread_x_cm is None else self.spread_x_cm

    @property
    def sy(self) -> float:
        return self.plant.spread_y_cm if self.spread_y_cm is None else self.spread_y_cm

    @property
    def h(self) -> float:
        return self.plant.height_cm if self.height_cm is None else self.height_cm

    @property
    def eff_count(self) -> int | None:
        return self.plant.default_count if self.count is None else self.count

    @property
    def potted(self) -> bool:
        return bool(self.pot_diameter_cm)

    @property
    def footprint(self) -> Footprint:
        return Footprint(self.x_cm, self.y_cm, self.sx, self.sy)


@dataclass(frozen=True)
class PairSpec:
    """A known good/bad interaction between two species (prototype RELATIONS row)."""

    a_id: str
    b_id: str
    kind: str  # "good" | "bad"
    reason: str
    confidence: str  # "documented" | "traditional"


@dataclass(frozen=True)
class Issue:
    """One rule finding. `type_label` and `message` match the prototype's
    `type` and `text`; `kind` + `message_key` are stable ids for the API
    and a future translation layer."""

    kind: str
    severity: str  # SEVERITY_*
    placement_ids: tuple[str, str]  # (a, b); equal for single-plant issues
    confidence: str  # CONF_*
    type_label: str  # prototype `type`, Spanish short label ("Muy juntas")
    message_key: str  # e.g. "issues.crowding"
    params: Mapping[str, object] = field(default_factory=lambda: MappingProxyType({}))
    message: str = ""  # prototype `text`, rendered Rioplatense Spanish
    fix: str | None = None  # placement id offered for the "ponela en maceta" fix


OBSTACLE_KINDS = ("wall", "roof", "tree", "cloth")


@dataclass(frozen=True)
class Obstacle:
    """A static shade the user draws on the plan (demo-v4 S7).

    The rectangle (top-left corner + size, in cm) is the patch of ground it
    keeps in shade, and `from_hour`-`to_hour` are the hours it blocks the
    sun there (local clock, `to_hour` exclusive). `blocks_pct` is the share
    of sunlight stopped: 100 for walls, roofs and trees; 35/50/65/80 for a
    shade cloth, which is sold by the percentage it blocks.
    """

    id: str
    kind: str  # OBSTACLE_KINDS
    x_cm: float
    y_cm: float
    width_cm: float
    length_cm: float
    from_hour: int
    to_hour: int
    blocks_pct: int = 100

    def covers(self, x: float, y: float) -> bool:
        return (
            self.x_cm <= x <= self.x_cm + self.width_cm
            and self.y_cm <= y <= self.y_cm + self.length_cm
        )


@dataclass(frozen=True)
class SunHours:
    """Sun reaching one point over the season's day.

    `light[k]` is the share of sun at hour `start + k` (1 = direct sun,
    0.5 = under a 50 % cloth, 0 = full shade). `effective` is the founder's
    rule, direct hours + cloth hours x pass-through: a conservative lower
    bound, since leaves near light saturation lose less than the cloth cuts.
    """

    start: int
    end: int
    light: tuple[float, ...]
    direct: int
    under_cloth: int
    effective: float
    covered_by: tuple[str, ...]  # obstacles whose rectangle holds the point


@dataclass(frozen=True)
class Space:
    """A garden/harvest area (prototype `space`).

    `orientation_deg` is the angle of the space's top edge measured clockwise
    from north (PRD's `north_angle_deg`): 0 means the top edge faces north,
    which is exactly what the prototype assumes.
    """

    width_cm: float  # prototype `w` (x axis)
    length_cm: float  # prototype `l` (y axis)
    placements: tuple[Placement, ...] = ()
    cell_size_cm: float = 10  # prototype `cell`
    depth_cm: float | None = None  # soil depth (raised beds)
    orientation_deg: float = 0.0
    latitude: float | None = MENDOZA_LATITUDE  # None -> manual `hemisphere`
    hemisphere: str = "south"  # fallback only, when latitude is None
    season: str = SEASON_TODAY  # SEASON_*
    today: date = field(default_factory=date.today)
    soil_ph: float | None = None  # known/likely pH; None -> unknown
    name: str = ""
    kind: str = "garden"
    obstacles: tuple[Obstacle, ...] = ()  # hand-drawn shade (walls, cloth...)


@dataclass(frozen=True)
class FreeSoil:
    pct: int
    area_m2: float


@dataclass(frozen=True)
class FreeSpot:
    x_cm: float
    y_cm: float
    ok: bool
