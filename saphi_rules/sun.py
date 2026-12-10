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
from saphi_rules.types import SEASON_SUMMER, SEASON_TODAY, SEASON_WINTER, Space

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
