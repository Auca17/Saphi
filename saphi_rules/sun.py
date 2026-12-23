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


# --- effective sun hours under hand-drawn shade (demo-v4 S7, S7b) -----

# Months when a shade cloth is a plus rather than a loss (southern count).
_SUMMER_MONTHS = (11, 12, 1, 2)

# Fallback sun needs (min, ideal hours of direct sun) per catalog `sun` enum,
# used until the catalog carries explicit `sun_hours_min`/`sun_hours_ideal`.
SUN_NEEDS = {"full": (6, 8), "partial": (3, 5), "shade": (1, 3)}

# How high up each solid thing blocks the sun, as a share of its height:
# a wall is solid from the ground, a tree's canopy starts a fifth of the way up,
# a roof or eave is a plane at the top (the ground under it gets side sun).
_SHADOW_FROM = {"wall": 0.0, "tree": 0.2, "roof": 1.0}


def _south_month(space: Space) -> int:
    """Month of the season date, shifted half a year north of the equator."""
    m = season_date(space).month
    return m if hemisphere(space) == "south" else (m + 5) % 12 + 1


def is_summer(space: Space) -> bool:
    """Hot months, when a shade cloth is a plus rather than a loss."""
    return _south_month(space) in _SUMMER_MONTHS


def solar_position(latitude: float, day_of_year: int, solar_hour: float) -> tuple[float, float]:
    """(elevation, azimuth) in degrees; azimuth clockwise from north.

    Same coarse declination as `noon_elevation`, and the exact formula
    `sunPos` uses in static/js/sandbox.js (pinned by a parity test).
    """
    phi = math.radians(latitude)
    decl = math.radians(23.44 * math.sin((2 * math.pi * (284 + day_of_year)) / 365))
    w = math.radians(15 * (solar_hour - 12))
    sin_e = math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.cos(w)
    elev = math.degrees(math.asin(clamp(sin_e, -1, 1)))
    az = (
        math.degrees(
            math.atan2(math.sin(w), math.cos(w) * math.sin(phi) - math.tan(decl) * math.cos(phi))
        )
        + 180
    ) % 360
    return elev, az


def sun_position(space: Space, clock_hour: float) -> tuple[float, float]:
    """Sun (elevation, azimuth) at a local clock hour for the space's season."""
    solar = clock_hour - (space.solar_noon_h - 12)
    return solar_position(effective_latitude(space), season_date(space).timetuple().tm_yday, solar)


def shadow_vector(
    height_cm: float, elev_deg: float, az_deg: float, orientation_deg: float
) -> tuple[float, float]:
    """Plan offset (cm) from an object's top to where its shadow lands.

    Points away from the sun; the plan's top edge faces `orientation_deg`
    (clockwise from north), x grows right and y grows down.
    """
    length = height_cm / math.tan(math.radians(elev_deg))
    a = math.radians(az_deg - orientation_deg)
    return -math.sin(a) * length, math.cos(a) * length


def in_shadow(o, x: float, y: float, dx: float, dy: float) -> bool:
    """Is (x, y) inside the shadow a solid object casts along (dx, dy)?

    The shadow is the footprint swept from t0 x (dx, dy) to the full
    vector, t0 by kind (_SHADOW_FROM). Trees are an ellipse inscribed in
    the footprint; walls and roofs the rectangle itself.
    """
    lo, hi = _SHADOW_FROM.get(o.kind, 0.0), 1.0
    if o.kind == "tree":
        a, b = o.width_cm / 2, o.length_cm / 2
        if a <= 0 or b <= 0:
            return False
        u0, v0 = (x - o.x_cm - a) / a, (y - o.y_cm - b) / b
        ux, vy = dx / a, dy / b
        qa = ux * ux + vy * vy
        qb = u0 * ux + v0 * vy
        qc = u0 * u0 + v0 * v0 - 1
        if qa < 1e-12:
            return qc <= 0
        disc = qb * qb - qa * qc
        if disc < 0:
            return False
        r = math.sqrt(disc)
        t1, t2 = (qb - r) / qa, (qb + r) / qa
        return max(t1, lo) <= min(t2, hi)
    for p, d, start, size in ((x, dx, o.x_cm, o.width_cm), (y, dy, o.y_cm, o.length_cm)):
        if abs(d) < 1e-9:
            if not start <= p <= start + size:
                return False
            continue
        t1, t2 = (p - start - size) / d, (p - start) / d
        if t1 > t2:
            t1, t2 = t2, t1
        lo, hi = max(lo, t1), min(hi, t2)
        if lo > hi:
            return False
    return True


def sun_times(space: Space) -> tuple[float, float] | None:
    """Approximate (sunrise, sunset) local clock hours; None in polar day/night."""
    phi = math.radians(effective_latitude(space))
    n = season_date(space).timetuple().tm_yday
    decl = math.radians(23.44 * math.sin((2 * math.pi * (284 + n)) / 365))
    c = -math.tan(phi) * math.tan(decl)
    if not -1 < c < 1:
        return None
    half = math.degrees(math.acos(c)) / 15
    return space.solar_noon_h - half, space.solar_noon_h + half


def daylight_window(space: Space) -> tuple[int, int]:
    """(first hour, end hour) of clock hours whose middle has the sun up."""
    hours = [h for h in range(24) if sun_position(space, h + 0.5)[0] > 0]
    if not hours:
        return 12, 12
    return hours[0], hours[-1] + 1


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
    """Hour-by-hour sun at a point. Each clock hour is judged at its middle:
    a solid object's shadow either covers the point (no direct sun) or not;
    a shade cloth over the point lets its pass-through share in."""
    start, end = daylight_window(space)
    solids = [o for o in space.obstacles if o.solid and o.height_cm > 0]
    # A solid object with no height but its own hours is an S7-style static
    # patch (the ground it shades, those hours): kept so older callers that
    # build Obstacles that way still read the same. It blocks like a cloth
    # of its blocks_pct (100 for solid kinds).
    legacy = [
        o
        for o in space.obstacles
        if o.solid and o.height_cm <= 0 and (o.from_hour, o.to_hour) != (0, 24)
    ]
    cloths = [o for o in (*legacy, *(o for o in space.obstacles if not o.solid)) if o.covers(x, y)]
    lost: dict[str, float] = {}
    light = []
    blocker: list[str | None] = []
    for hour in range(start, end):
        f = 1.0
        by = None
        elev, az = sun_position(space, hour + 0.5)
        for o in solids:
            dx, dy = shadow_vector(o.height_cm, elev, az, space.orientation_deg)
            if in_shadow(o, x, y, dx, dy):
                lost[o.id] = lost.get(o.id, 0) + f
                f = 0.0
                by = o.id
                break
        blocker.append(by)
        for o in cloths:
            if f and o.from_hour <= hour < o.to_hour:
                cut = f * clamp(o.blocks_pct, 0, 100) / 100
                lost[o.id] = lost.get(o.id, 0) + cut
                f -= cut
        light.append(round(f, 4))
    return SunHours(
        start=start,
        end=end,
        light=tuple(light),
        direct=sum(1 for f in light if f >= 1),
        under_cloth=sum(1 for f in light if 0 < f < 1),
        effective=round(sum(light), 4),
        covered_by=tuple(o.id for o in space.obstacles if o.id in lost),
        lost_by=tuple((o.id, round(lost[o.id], 4)) for o in space.obstacles if o.id in lost),
        blocker=tuple(blocker),
    )


def hour_ranges(hours: list[int]) -> str:
    """[7, 8, 9, 15, 16] -> "de 7 a 10 h y de 15 a 17 h" (end exclusive)."""
    spans: list[list[int]] = []
    for h in sorted(hours):
        if spans and spans[-1][1] == h:
            spans[-1][1] = h + 1
        else:
            spans.append([h, h + 1])
    parts = [f"de {a} a {b} h" for a, b in spans]
    return " y ".join(parts) if len(parts) <= 2 else ", ".join(parts[:-1]) + " y " + parts[-1]
