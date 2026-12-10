"""Weather services (M4): zones and the daily Open-Meteo fetch.

Coordinates: each waitlist `Zone` gets one representative point inside its
department (rounded to 2 decimals; Open-Meteo snaps to its own ~10 km grid).
"otra" falls back to Mendoza Capital — documented in docs/weather.md.
"""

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
# Exactly the daily params from BUILD.md §6 M4 — do not extend without a spec change.
DAILY_PARAMS = (
    "temperature_2m_max,temperature_2m_min,precipitation_sum,"
    "precipitation_probability_max,wind_gusts_10m_max,"
    "relative_humidity_2m_min,weather_code"
)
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


def parse_daily(payload: dict) -> list[dict]:
    """Turn the Open-Meteo `daily` block into per-day field dicts."""
    daily = payload["daily"]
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
                "weather_code": daily["weather_code"][i],
            }
        )
    return days


def upsert_days(zone: Zone, days: list[dict]) -> int:
    """Idempotent upsert keyed on (zone, date); returns days written."""
    from .models import Forecast

    for day in days:
        Forecast.objects.update_or_create(zone=zone.value, date=day.pop("date"), defaults=day)
    return len(days)


# --- Alerts (BUILD.md §6 M4 / S2) -------------------------------------------

HAIL_CODES = {96, 99}  # WMO thunderstorm with hail
# Display order: most destructive first (the strip shows alerts[0]).
ALERT_SEVERITY = ("granizo", "zonda", "helada", "lluvia", "calor")


def alerts_for_day(d) -> list[str]:
    """The alert ids for one forecast day, ordered by severity."""
    found = set()
    if d.weather_code in HAIL_CODES:
        found.add("granizo")
    if d.temperature_min_c is not None and d.temperature_min_c <= 2:
        found.add("helada")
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
    "lluvia": (
        "Está en ámbar porque se esperan más de 20 mm de lluvia: los frutos "
        "bajos se pueden pudrir y las macetas, inundar."
    ),
    "calor": (
        "Está en ámbar porque pasa los 32 °C: los cultivos de hoja se pueden "
        "espigar y las hojas blandas, quemar."
    ),
}
ALERT_LABELS = {
    "granizo": "Granizo",
    "zonda": "Zonda",
    "helada": "Helada",
    "lluvia": "Lluvia",
    "calor": "Calor",
}
ALERT_ICONS = {
    "granizo": "wx-hail",
    "zonda": "wx-zonda",
    "helada": "wx-frost",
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


def _weekday(d: _date) -> str:
    return date_format(d, "l")  # es-ar locale → "viernes"


def day_label(d: _date, today: _date) -> str:
    """'Hoy' / 'Mañana' / weekday name (capitalized), like the prototype."""
    off = (d - today).days
    if off <= 0:
        return "Hoy"
    if off == 1:
        return "Mañana"
    return _weekday(d).capitalize()


def alert_title(alert: str) -> str:
    """'Alerta de granizo' — lowercase, except the proper noun Zonda."""
    label = "Zonda" if alert == "zonda" else ALERT_LABELS[alert].lower()
    return f"Alerta de {label}"
