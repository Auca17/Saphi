"""Sun position math — port of the prototype's `hemi`, `latitude`,
`seasonDate`, `noonElevation`, `shadowLen` and `seasonLabel`.

Noon elevation uses a coarse declination estimate (good enough to size a
shadow on a garden grid, not an ephemeris). Dates are plain `date`s; the
prototype reads the real clock, the engine takes `space.today` instead so
results are reproducible.
"""

import math
from datetime import date

from saphi_rules._js import js_round
from saphi_rules.geometry import clamp
from saphi_rules.types import SEASON_SUMMER, SEASON_TODAY, SEASON_WINTER, Space, SunHours

_SEASON_LABELS = {
    SEASON_TODAY: "hoy",
    SEASON_WINTER: "en pleno invierno",
    SEASON_SUMMER: "en pleno verano",
}


def hemisphere(space: Space) -> str:
    """Prototype `hemi()`: sign of the latitude when known, manual choice else."""
    if space.latitude is not None:
        return "south" if space.latitude < 0 else "north"
    return space.hemisphere


def effective_latitude(space: Space) -> float:
    """Prototype `latitude()`: user latitude, else a per-hemisphere default."""
    if space.latitude is not None:
        return space.latitude
    return -34.6 if space.hemisphere == "south" else 40.4


def season_date(space: Space) -> date:
    """Prototype `seasonDate()`: solstice dates for the season selector."""
    y = space.today.year
    south = hemisphere(space) == "south"
    if space.season == SEASON_WINTER:
        return date(y, 6 if south else 12, 21)
    if space.season == SEASON_SUMMER:
        return date(y, 12 if south else 6, 21)
    return space.today


def noon_elevation(space: Space) -> float:
    """Prototype `noonElevation()`: solar elevation (degrees) at solar noon."""
    n = season_date(space).timetuple().tm_yday
    decl = 23.44 * math.sin((2 * math.pi * (284 + n)) / 365)
    return clamp(90 - abs(effective_latitude(space) - decl), 5, 90)


def shadow_len(height_cm: float, space: Space) -> float:
    """Prototype `shadowLen(h)`: noon shadow length in cm."""
    return js_round(height_cm / math.tan(math.radians(noon_elevation(space))))


def season_label(space: Space) -> str:
    """Prototype `seasonLabel()`: Spanish label used inside Sombra messages."""
    return _SEASON_LABELS[space.season]


# --- effective sun hours under hand-drawn shade (demo-v4 S7) -----------

# Daylight window (first hour, end hour) by southern-hemisphere month, in
# local clock time. A plain table, not an ephemeris: Mendoza runs roughly
# 7-20 h in summer, 8-18 h in winter and 8-19 h in between. Good enough to
# weigh "the wall shades it from 7 to 16" against a plant's 6 hours.
_SUMMER_MONTHS = (11, 12, 1, 2)
_WINTER_MONTHS = (5, 6, 7, 8)
_WINDOW_SUMMER = (7, 20)
_WINDOW_WINTER = (8, 18)
_WINDOW_SHOULDER = (8, 19)

# Fallback sun needs (min, ideal hours of direct sun) per catalog `sun` enum,
# used until the catalog carries explicit `sun_hours_min`/`sun_hours_ideal`.
SUN_NEEDS = {"full": (6, 8), "partial": (3, 5), "shade": (1, 3)}


def _south_month(space: Space) -> int:
    """Month of the season date, shifted half a year north of the equator."""
    m = season_date(space).month
    return m if hemisphere(space) == "south" else (m + 5) % 12 + 1


def is_summer(space: Space) -> bool:
    """Hot months, when a shade cloth is a plus rather than a loss."""
    return _south_month(space) in _SUMMER_MONTHS


def daylight_window(space: Space) -> tuple[int, int]:
    """(first hour, end hour) of usable daylight for the season."""
    m = _south_month(space)
    if m in _SUMMER_MONTHS:
        return _WINDOW_SUMMER
    if m in _WINTER_MONTHS:
        return _WINDOW_WINTER
    return _WINDOW_SHOULDER


def sun_needs(plant) -> tuple[float, float]:
    """(min, ideal) hours of sun. Reads the catalog's optional hour fields
    when present, else falls back to the `sun` enum."""
    d_min, d_ideal = SUN_NEEDS.get(getattr(plant, "sun", "full"), SUN_NEEDS["full"])
    lo = getattr(plant, "sun_hours_min", None)
    hi = getattr(plant, "sun_hours_ideal", None)
    lo = d_min if lo is None else lo
    hi = d_ideal if hi is None else hi
    return lo, max(lo, hi)


def sun_hours_at(space: Space, x: float, y: float) -> SunHours:
    """Hour-by-hour sun at a point, given the space's shade objects."""
    start, end = daylight_window(space)
    over = [o for o in space.obstacles if o.covers(x, y)]
    light = []
    for hour in range(start, end):
        f = 1.0
        for o in over:
            if o.from_hour <= hour < o.to_hour:
                f *= 1 - clamp(o.blocks_pct, 0, 100) / 100
        light.append(round(f, 4))
    return SunHours(
        start=start,
        end=end,
        light=tuple(light),
        direct=sum(1 for f in light if f >= 1),
        under_cloth=sum(1 for f in light if 0 < f < 1),
        effective=round(sum(light), 4),
        covered_by=tuple(o.id for o in over),
    )
