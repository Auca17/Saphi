"""Weather services (M4): zones, Open-Meteo fetch, and the user-plant seam.

Coordinates: each waitlist `Zone` gets one representative point inside its
department (rounded to 2 decimals; Open-Meteo snaps to its own ~10 km grid).
"otra" falls back to Mendoza Capital — documented in docs/weather.md.
"""

import dataclasses
import json
import logging
import time
import urllib.parse
import urllib.request
from datetime import date as _date

from django.utils.formats import date_format

from apps.waitlist.models import Zone

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
# The daily params from BUILD.md §6 M4, plus max humidity (demo-v4 S6)
# and FAO ET0 (v4 water-loss note). Do not extend without a spec change.
DAILY_PARAMS = (
    "temperature_2m_max,temperature_2m_min,precipitation_sum,"
    "precipitation_probability_max,wind_gusts_10m_max,"
    "relative_humidity_2m_min,weather_code,relative_humidity_2m_max,"
    "et0_fao_evapotranspiration"
)
# Open-Meteo has no daily dew point (checked 2026-12-15). The hourly series
# is reduced to one minimum per day in parse_daily.
HOURLY_PARAMS = "dew_point_2m"
TIMEZONE = "America/Argentina/Mendoza"
FORECAST_DAYS = 5
TIMEOUT_SECONDS = 15
FETCH_ATTEMPTS = 3  # 1 try + 2 retries, with 1 s / 2 s backoff

# Representative point per zone (lat, lon), rounded to 2 decimals.
# "otra" (anywhere else) maps to Mendoza Capital as a sane default.
ZONE_COORDS = {
    Zone.CAPITAL: (-32.89, -68.84),
    Zone.GODOY_CRUZ: (-32.93, -68.84),
    Zone.GUAYMALLEN: (-32.90, -68.70),
    Zone.LAS_HERAS: (-32.85, -68.80),
    Zone.LUJAN_DE_CUYO: (-33.04, -68.88),
    Zone.MAIPU: (-32.98, -68.79),
    Zone.SAN_MARTIN: (-33.08, -68.47),
    Zone.TUNUYAN: (-33.58, -69.02),
    Zone.SAN_RAFAEL: (-34.62, -68.33),
    Zone.OTRA: (-32.89, -68.84),
}


def zone_latitude(zone: str | None) -> float | None:
    """Latitude for shade checks, or None to keep the rules-engine default.

    Reuses ``ZONE_COORDS``. Unknown zones and ``otra`` stay on the Mendoza
    default (the engine's ``MENDOZA_LATITUDE``), same as a user with no zone.
    """
    if not zone or zone == Zone.OTRA:
        return None
    coords = ZONE_COORDS.get(zone)
    if coords is None:
        return None
    return coords[0]


def zones_in_use() -> list[Zone]:
    """Zones that actually need a forecast: user zones + waitlist signup zones.

    Falls back to Capital so the first deploy has data before anyone picks.
    """
    from apps.accounts.models import User
    from apps.waitlist.models import Signup

    used = set(
        User.objects.exclude(zone__isnull=True)
        .exclude(zone="")
        .values_list("zone", flat=True)
        .distinct()
    )
    used.update(Signup.objects.values_list("zone", flat=True).distinct())
    zones = [z for z in Zone if z.value in used]
    return zones or [Zone.CAPITAL]


def forecast_url(zone: Zone) -> str:
    """Open-Meteo request URL for a zone (5 days, Mendoza timezone)."""
    lat, lon = ZONE_COORDS[zone]
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": DAILY_PARAMS,
            "hourly": HOURLY_PARAMS,
            "timezone": TIMEZONE,
            "forecast_days": FORECAST_DAYS,
        },
        safe=",",  # keep the daily= list literal, as spec'd in BUILD.md
    )
    return f"{OPEN_METEO_URL}?{query}"


def _open(url: str, timeout: int):
    return urllib.request.urlopen(url, timeout=timeout)  # noqa: S310 — fixed HTTPS endpoint


def _backoff(attempt: int) -> None:
    time.sleep(attempt)  # 1 s, then 2 s between retries


def fetch_json(url: str) -> dict:
    """GET a JSON payload with a timeout and retry-with-backoff on failure."""
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        try:
            with _open(url, TIMEOUT_SECONDS) as response:
                return json.loads(response.read())
        except Exception:
            if attempt == FETCH_ATTEMPTS:
                raise
            _backoff(attempt)
    raise AssertionError("unreachable")


def refresh_zone(zone: Zone) -> int:
    """Fetch one zone and upsert its 5 days; returns the number of days saved."""
    payload = fetch_json(forecast_url(zone))
    return upsert_days(zone, parse_daily(payload))


def _dew_point_mins(payload: dict, dates: list) -> list:
    """Lowest hourly dew point for each daily date, or None when absent."""
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    points = hourly.get("dew_point_2m") or []
    lowest: dict[str, float] = {}
    for stamp, value in zip(times, points, strict=False):
        if value is None or not stamp:
            continue
        day = stamp[:10]
        current = lowest.get(day)
        lowest[day] = value if current is None else min(current, value)
    return [lowest.get(day) for day in dates]


def parse_daily(payload: dict) -> list[dict]:
    """Turn the Open-Meteo `daily` block into per-day field dicts."""
    daily = payload["daily"]
    # Older cached payloads and fixtures may lack max humidity: keep None.
    n = len(daily["time"])
    # Older cached payloads and fixtures may lack these: keep None.
    humidity_max = daily.get("relative_humidity_2m_max") or [None] * n
    et0 = daily.get("et0_fao_evapotranspiration") or [None] * n
    dew_mins = _dew_point_mins(payload, daily["time"])
    days = []
    for i, day in enumerate(daily["time"]):
        days.append(
            {
                "date": day,
                "temperature_max_c": daily["temperature_2m_max"][i],
                "temperature_min_c": daily["temperature_2m_min"][i],
                "precipitation_mm": daily["precipitation_sum"][i],
                "precipitation_probability": daily["precipitation_probability_max"][i],
                "wind_gusts_kmh": daily["wind_gusts_10m_max"][i],
                "humidity_min_pct": daily["relative_humidity_2m_min"][i],
                "humidity_max_pct": humidity_max[i],
                "et0_mm": et0[i],
                "dew_point_min_c": dew_mins[i],
                "weather_code": daily["weather_code"][i],
            }
        )
    return days


DRY_AIR_PCT = 20  # same threshold the Zonda heuristic uses
HUMID_AIR_PCT = 45


def humidity_note(forecast) -> dict:
    """Air humidity in beginner words: a label and what it means for watering.

    Keyed on the day's lowest humidity (the hot afternoon), which is what dries
    soil and leaves in Mendoza.
    """
    low = forecast.humidity_min_pct
    if low is None:
        return {}
    if low <= DRY_AIR_PCT:
        label = "Aire muy seco"
        tip = "La tierra y las hojas se secan rápido: regá temprano y cubrí la tierra con mantillo."
    elif low < HUMID_AIR_PCT:
        label = "Aire seco"
        tip = "Lo normal en Mendoza. Tocá la tierra con el dedo antes de regar."
    else:
        label = "Aire húmedo"
        tip = "La tierra tarda más en secarse: no riegues de más."
    return {"label": label, "tip": tip}


# Mendoza summer ET0 (FAO grass reference) is often 6–8 mm/day. Below 3 mm
# is a cool or cloudy day. 3–6 mm is an ordinary day. Above 6 mm the soil
# can lose a full watering by afternoon, so the user should check it then.
LOW_ET0_MM = 3
HIGH_ET0_MM = 6


def watering_note(forecast) -> dict:
    """How much water the soil loses today, in beginner words.

    ``et0_mm`` is Open-Meteo's daily FAO ET0: millimetres a well-watered
    grass field would lose. We never say "evapotranspiración".
    """
    mm = getattr(forecast, "et0_mm", None)
    if mm is None:
        return {}
    if mm < LOW_ET0_MM:
        label = "La tierra pierde poca agua"
        tip = "Día fresco o nublado. Igual tocá la tierra antes de regar."
    elif mm <= HIGH_ET0_MM:
        label = "Pierde agua normal"
        tip = "Lo habitual. Regá si la tierra está seca a 2 cm."
    else:
        label = "Pierde mucha agua: revisá la tierra a la tarde"
        tip = (
            "En verano la tierra de Mendoza suele perder 6 a 8 mm. "
            "Si está seca, regá temprano o al atardecer, nunca a la siesta."
        )
    return {"label": label, "tip": tip}


def upsert_days(zone: Zone, days: list[dict]) -> int:
    """Idempotent upsert keyed on (zone, date); returns days written."""
    from .models import Forecast

    for day in days:
        Forecast.objects.update_or_create(zone=zone.value, date=day.pop("date"), defaults=day)
    return len(days)


def user_plant_traits(user) -> list:
    """The plants a user grows, for trait-based precautions."""
    from apps.spaces.models import Placement

    placements = Placement.objects.filter(space__user=user).select_related("plant", "space")
    return [
        UserPlant(
            key=p.plant.slug,
            name=p.plant.name,
            traits=tuple(p.plant.traits),
            potted=bool(p.pot_diameter_cm),
            harvest_space=p.space.kind == "harvest",
        )
        for p in placements
    ]


# --- Alerts (BUILD.md §6 M4 / S2) -------------------------------------------

HAIL_CODES = {96, 99}  # WMO thunderstorm with hail
# Display order: most destructive first (the strip shows alerts[0]).
ALERT_SEVERITY = ("granizo", "zonda", "helada", "helada_negra", "lluvia", "calor")
# Shelter minimum at or below this can still mean a ground frost in Mendoza.
BLACK_FROST_MIN_C = 4
# Dew point at or below this: the air is too dry for frost to settle on the
# leaves. A humid night just above 2 °C keeps its dew point near the air
# temperature (above this line) and must not fire.
BLACK_FROST_DEW_C = -2


def _black_frost(d) -> bool:
    """Cold and dry enough for helada negra. Missing dew point never qualifies."""
    dew = getattr(d, "dew_point_min_c", None)
    return (
        d.temperature_min_c is not None
        and d.temperature_min_c <= BLACK_FROST_MIN_C
        and dew is not None
        and dew <= BLACK_FROST_DEW_C
    )


def alerts_for_day(d) -> list[str]:
    """The alert ids for one forecast day, ordered by severity."""
    found = set()
    if d.weather_code in HAIL_CODES:
        found.add("granizo")
    if d.temperature_min_c is not None and d.temperature_min_c <= 2:
        found.add("helada")
    if _black_frost(d):
        found.add("helada_negra")
    # Zonda heuristic (docs/weather.md): hot + gusty + very dry.
    zonda = (
        (d.temperature_max_c or 0) >= 32
        and (d.wind_gusts_kmh or 0) >= 45
        and (d.humidity_min_pct is not None and d.humidity_min_pct <= 20)
    )
    if zonda:
        found.add("zonda")
    elif (d.temperature_max_c or 0) >= 32:
        found.add("calor")
    if (d.precipitation_mm or 0) >= 20:
        found.add("lluvia")
    return [a for a in ALERT_SEVERITY if a in found]


# Why each alert is amber — prototype copy, shown on the day detail sheet.
ALERT_WHY = {
    "granizo": (
        "Está en ámbar porque hay chance de tormenta con granizo, que en pocos "
        "minutos rompe hojas, flores y frutos."
    ),
    "zonda": (
        "Está en ámbar porque se espera viento Zonda, caliente y muy seco, que "
        "deshidrata las plantas en pocas horas."
    ),
    "helada": (
        "Está en ámbar porque la mínima baja a 2 °C o menos, y las plantas "
        "sensibles al frío pueden morir en una noche."
    ),
    "helada_negra": (
        "Está en ámbar porque la noche va a ser fría y el aire está muy seco. "
        "Puede congelar las plantas sin que se vea escarcha: es la helada negra."
    ),
    "lluvia": (
        "Está en ámbar porque se esperan más de 20 mm de lluvia: los frutos "
        "bajos se pueden pudrir y las macetas, inundar."
    ),
    "calor": (
        "Está en ámbar porque pasa los 32 °C: los cultivos de hoja se pueden "
        "espigar y las hojas blandas, quemar."
    ),
}
# General advice per alert, shown when no plant-specific precaution applies
# (e.g. the user has not added plants yet). Never "skip watering" (CR-8).
ALERT_GENERIC = {
    "granizo": (
        "Si podés, cubrí las plantas con malla antigranizo o una tela liviana "
        "y entrá las macetas bajo techo."
    ),
    "zonda": (
        "Regá temprano a la mañana, entrá o reparé las macetas y evitá podar o trasplantar ese día."
    ),
    "helada": (
        "A la tarde cubrí las plantas sensibles con una tela o cartón y acercá "
        "las macetas a una pared."
    ),
    "helada_negra": (
        "Al atardecer cubrí las plantas sensibles y regá la tierra a la tarde: "
        "la tierra húmeda guarda el calor."
    ),
    "lluvia": ("Fijate que las macetas drenen bien y levantá los frutos que tocan el suelo."),
    "calor": ("Regá temprano o al atardecer y dales media sombra a las plantas de hoja."),
}
ALERT_LABELS = {
    "granizo": "Granizo",
    "zonda": "Zonda",
    "helada": "Helada",
    "helada_negra": "Helada negra",
    "lluvia": "Lluvia",
    "calor": "Calor",
}
ALERT_ICONS = {
    "granizo": "wx-hail",
    "zonda": "wx-zonda",
    "helada": "wx-frost",
    "helada_negra": "wx-frost",
    "lluvia": "wx-rain",
    "calor": "wx-heat",
}


def icon_for_day(d) -> str:
    """Weather icon id for a day: primary alert, else the WMO code."""
    alerts = alerts_for_day(d)
    if alerts:
        return ALERT_ICONS[alerts[0]]
    code = d.weather_code or 0
    if code in (0, 1):
        return "wx-sun"
    if code in (95, 96, 99):
        return "wx-storm"
    if code in (71, 73, 75, 77, 85, 86):
        return "wx-frost"
    if code >= 51:
        return "wx-rain"
    return "wx-cloud"


ALERT_SUMMARY = {
    "granizo": "Posible tormenta con granizo",
    "zonda": "Viento Zonda: caliente y muy seco",
    "helada": "Soleado, noche muy fría",
    "helada_negra": "Noche fría y seca, sin escarcha",
    "lluvia": "Lluvia fuerte",
    "calor": "Calor fuerte",
}


def _code_summary(code: int) -> str:
    """Short Rioplatense summary for a WMO weather code."""
    if code in (0, 1):
        return "Despejado"
    if code == 2:
        return "Algo de nubes"
    if code == 3:
        return "Nublado"
    if code in (45, 48):
        return "Neblina"
    if code in (51, 53, 55, 56, 57):
        return "Llovizna"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "Lluvia"
    if code in (71, 73, 75, 77, 85, 86):
        return "Nieve"
    if code == 95:
        return "Tormenta"
    if code in HAIL_CODES:
        return "Tormenta con granizo"
    return "Variable"


def summary_for_day(d) -> str:
    """One-line summary shown under the day name (alert beats WMO code)."""
    alerts = alerts_for_day(d)
    return ALERT_SUMMARY[alerts[0]] if alerts else _code_summary(d.weather_code or 0)


def day_label(d: _date, today: _date, short: bool = False) -> str:
    """'Hoy' / 'Mañana' / weekday name (capitalized), like the prototype.

    The 5-day strip uses the short form ("Dom") — a full weekday name like
    "Miércoles" is wider than a forecast cell at 320 px.
    """
    off = (d - today).days
    if off <= 0:
        return "Hoy"
    if short:
        # es-ar locale → "dom"; Django drops the accents the prototype has.
        label = date_format(d, "D").capitalize()
        return {"Sab": "Sáb", "Mie": "Mié"}.get(label, label)
    if off == 1:
        return "Mañana"
    return _weekday(d).capitalize()


def alert_title(alert: str) -> str:
    """'Alerta de granizo' — lowercase, except the proper noun Zonda."""
    label = "Zonda" if alert == "zonda" else ALERT_LABELS[alert].lower()
    return f"Alerta de {label}"


# --- Precautions (S3 — logic and copy ported from the prototype) -------------


@dataclasses.dataclass(frozen=True)
class UserPlant:
    """One plant the user grows, read from their spaces."""

    key: str
    name: str
    traits: tuple = ()
    potted: bool = False
    harvest_space: bool = False


@dataclasses.dataclass(frozen=True)
class Precaution:
    """One weather precaution card for the Hoy list and the day sheet."""

    key: str  # stable: "<kind>-<YYYY-MM-DD>"
    date: _date
    kind: str  # granizo | zonda | lluvia-frutos | lluvia-riego | calor | helada
    short: str
    title: str
    text: str
    pids: tuple = ()


def _weekday(d: _date) -> str:
    return date_format(d, "l")  # es-ar locale → "viernes"


def _on_day(off: int, d: _date) -> str:
    return "hoy" if off == 0 else "mañana" if off == 1 else f"el {_weekday(d)}"


def _before_day(off: int, d: _date) -> str:
    return (
        "hoy mismo" if off == 0 else "antes de mañana" if off == 1 else f"antes del {_weekday(d)}"
    )


def _night_of(off: int, d: _date) -> str:
    return (
        "esta noche"
        if off == 0
        else "mañana a la noche"
        if off == 1
        else f"el {_weekday(d)} a la noche"
    )


def _plants_with(plants, trait):
    return {p.key for p in plants if trait in p.traits}


def precautions(days, plants) -> list[Precaution]:
    """The prototype's precaution rules against a 5-day forecast.

    `days`: forecast objects (Forecast rows or attribute-matching stubs),
    ordered from today. `plants`: UserPlant entries from user_plant_traits().
    Never tells the user to skip watering — no soil sensor exists (CR-8).
    """
    out = []

    def find(pred):
        return next((i for i, d in enumerate(days) if pred(d)), None)

    hail_i = find(lambda d: d.weather_code in HAIL_CODES)
    zonda_i = find(
        lambda d: (
            (d.temperature_max_c or 0) >= 32
            and (d.wind_gusts_kmh or 0) >= 45
            and (d.humidity_min_pct is not None and d.humidity_min_pct <= 20)
        )
    )
    rain_i = find(lambda d: (d.precipitation_mm or 0) >= 20)
    heat_i = find(lambda d: (d.temperature_max_c or 0) >= 32)
    frost_i = find(lambda d: d.temperature_min_c is not None and d.temperature_min_c <= 2)

    if hail_i is not None:
        d = days[hail_i]
        # every crop in a harvest space, plus soft-leaved ornamentals
        ids = {p.key for p in plants if p.harvest_space or "softLeaf" in p.traits}
        if ids:
            out.append(
                Precaution(
                    key=f"granizo-{d.date:%Y-%m-%d}",
                    date=d.date,
                    kind="granizo",
                    short="Cubrí la huerta del granizo",
                    title=f"Cubrí la huerta y las plantas delicadas con tela antigranizo "
                    f"o media sombra {_before_day(hail_i, d.date)}",
                    text=f"{d.precipitation_probability or 0}% de probabilidad de tormenta "
                    f"con granizo. Las hojas tiernas y los frutos se rompen con el golpe.",
                    pids=tuple(sorted(ids)),
                )
            )
    if zonda_i is not None:
        d = days[zonda_i]
        potted = {p.key for p in plants if p.potted}
        out.append(
            Precaution(
                key=f"zonda-{d.date:%Y-%m-%d}",
                date=d.date,
                kind="zonda",
                short="Regá temprano y protegé las macetas",
                title="Regá temprano y protegé del viento caliente las plantas jóvenes "
                "y las que están en maceta",
                text=f"Zonda {_on_day(zonda_i, d.date)}, con hasta "
                f"{d.temperature_max_c:g} °C y aire muy seco. "
                f"La tierra de las macetas se seca en pocas horas.",
                pids=tuple(sorted(potted)),
            )
        )
    if rain_i is not None:
        d = days[rain_i]
        low = _plants_with(plants, "lowFruit")
        if low:
            out.append(
                Precaution(
                    key=f"lluvia-frutos-{d.date:%Y-%m-%d}",
                    date=d.date,
                    kind="lluvia-frutos",
                    short="Levantá los frutos del suelo",
                    title=f"Levantá los frutos del suelo {_before_day(rain_i, d.date)}",
                    text=f"Se esperan {d.precipitation_mm:g} mm de lluvia. Los morrones, "
                    f"tomates y frutillas apoyados en tierra mojada se pueden pudrir. "
                    f"Poné paja abajo o atá las ramas bajas.",
                    pids=tuple(sorted(low)),
                )
            )
    # Only when the week brings meaningful rain; never says "skip watering"
    # without a soil sensor — it teaches to check the soil first (CR-8).
    total = sum(d.precipitation_mm or 0 for d in days)
    if total >= 20:
        wettest_i = max(range(len(days)), key=lambda i: days[i].precipitation_mm or 0)
        d = days[wettest_i]
        out.append(
            Precaution(
                key=f"lluvia-riego-{d.date:%Y-%m-%d}",
                date=d.date,
                kind="lluvia-riego",
                short="Regá menos esta semana",
                title="Regá menos esta semana",
                text=f"Se esperan unos {total:g} mm de lluvia. Antes de regar, tocá la "
                f"tierra: si está húmeda a 2 cm, esperá un día. Fijate que las "
                f"macetas drenen bien.",
            )
        )
    if heat_i is not None and heat_i != zonda_i:
        # the Zonda precaution already covers heat on that day
        d = days[heat_i]
        hot = _plants_with(plants, "heatBolt")
        if hot:
            out.append(
                Precaution(
                    key=f"calor-{d.date:%Y-%m-%d}",
                    date=d.date,
                    kind="calor",
                    short="Protegé del calor",
                    title=f"Protegé del calor {_on_day(heat_i, d.date)}",
                    text=f"Se esperan {d.temperature_max_c:g} °C. La lechuga se puede "
                    f"espigar y las hojas de la hortensia, quemar. Regá temprano "
                    f"y poné media sombra a la tarde.",
                    pids=tuple(sorted(hot)),
                )
            )
    if frost_i is not None:
        d = days[frost_i]
        tender = _plants_with(plants, "frostTender")
        if tender:
            out.append(
                Precaution(
                    key=f"helada-{d.date:%Y-%m-%d}",
                    date=d.date,
                    kind="helada",
                    short="Tapá las plantas sensibles",
                    title=f"Tapá las plantas sensibles {_night_of(frost_i, d.date)}",
                    text=f"Se esperan {d.temperature_min_c:g} °C. Cubrilas con tela "
                    f"antiheladas antes de que baje el sol.",
                    pids=tuple(sorted(tender)),
                )
            )
    dry_i = find(_black_frost)
    if dry_i is not None:
        d = days[dry_i]
        tender = _plants_with(plants, "frostTender")
        if tender:
            out.append(
                Precaution(
                    key=f"helada-negra-{d.date:%Y-%m-%d}",
                    date=d.date,
                    kind="helada-negra",
                    short="Cubrí y regá antes de la noche seca",
                    title=f"Cubrí las plantas sensibles {_night_of(dry_i, d.date)}",
                    text=(
                        "Al atardecer cubrí las plantas sensibles y regá la tierra a la tarde: "
                        "la tierra húmeda guarda el calor."
                    ),
                    pids=tuple(sorted(tender)),
                )
            )
    return out
