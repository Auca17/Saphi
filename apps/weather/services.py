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
