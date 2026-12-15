"""Dry-frost risk (helada negra): a cold, dry night can freeze plants with no frost."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

import pytest
from django.utils import timezone

from apps.waitlist.models import Zone
from apps.weather import services
from apps.weather.models import Forecast
from apps.weather.services import UserPlant, alerts_for_day, precautions

pytestmark = pytest.mark.django_db

TODAY = date(2026, 12, 10)
WHY = (
    "Está en ámbar porque la noche va a ser fría y el aire está muy seco. "
    "Puede congelar las plantas sin que se vea escarcha: es la helada negra."
)
ADVICE = (
    "Al atardecer cubrí las plantas sensibles y regá la tierra a la tarde: "
    "la tierra húmeda guarda el calor."
)


def day(i, **kw):
    base = {
        "date": TODAY + timedelta(days=i),
        "temperature_max_c": 18.0,
        "temperature_min_c": 10.0,
        "precipitation_mm": 0.0,
        "precipitation_probability": 0,
        "wind_gusts_kmh": 10.0,
        "humidity_min_pct": 40.0,
        "weather_code": 0,
    }
    return NS(**{**base, **kw})


def _payload(hourly=None):
    payload = {
        "daily": {
            "time": ["2026-12-16"],
            "temperature_2m_max": [18],
            "temperature_2m_min": [3],
            "precipitation_sum": [0],
            "precipitation_probability_max": [0],
            "wind_gusts_10m_max": [10],
            "relative_humidity_2m_min": [20],
            "weather_code": [0],
        }
    }
    if hourly is not None:
        payload["hourly"] = hourly
    return payload


@pytest.fixture
def client_capital(client, django_user_model):
    user = django_user_model.objects.create_user(
        "vecina@example.com", onboarding="done", zone="capital"
    )
    client.force_login(user)
    return client


def test_forecast_url_asks_for_hourly_dew_point():
    assert "hourly=dew_point_2m" in services.forecast_url(Zone.CAPITAL)


def test_parse_takes_the_day_minimum_dew_point_and_tolerates_its_absence():
    parsed = services.parse_daily(
        _payload(
            hourly={
                "time": ["2026-12-16T21:00", "2026-12-16T22:00", "2026-12-16T23:00"],
                "dew_point_2m": [1.0, -6.5, -3.0],
            }
        )
    )
    assert parsed[0]["dew_point_min_c"] == -6.5
    assert services.parse_daily(_payload())[0]["dew_point_min_c"] is None


def test_dry_cold_night_raises_black_frost():
    alerts = alerts_for_day(day(0, temperature_min_c=3.0, dew_point_min_c=-6.5))
    assert "helada_negra" in alerts
    assert "helada" not in alerts
    assert services.ALERT_WHY["helada_negra"] == WHY


def test_humid_night_above_two_degrees_does_not():
    alerts = alerts_for_day(day(0, temperature_min_c=3.0, dew_point_min_c=1.0))
    assert "helada_negra" not in alerts
    assert "helada" not in alerts


def test_missing_dew_point_does_not_raise_black_frost():
    assert "helada_negra" not in alerts_for_day(day(0, temperature_min_c=3.0))


def test_classic_frost_still_fires_at_two_degrees():
    assert "helada" in alerts_for_day(day(0, temperature_min_c=2.0))
    assert "helada" not in alerts_for_day(day(0, temperature_min_c=2.01))
    assert services.ALERT_WHY["helada"].startswith("Está en ámbar porque la mínima baja a 2 °C")


def test_precaution_covers_sensitive_plants_and_waters_the_soil():
    plants = [UserPlant(key="albahaca", name="Albahaca", traits=("frostTender",))]
    out = precautions(
        [day(0, temperature_min_c=3.0, dew_point_min_c=-6.5)],
        plants,
    )
    frost = next(p for p in out if p.kind == "helada-negra")
    assert ADVICE in frost.text


def test_day_sheet_explains_black_frost(client_capital):
    d = Forecast.objects.create(
        zone="capital",
        date=timezone.localdate() + timedelta(days=1),
        temperature_max_c=18.0,
        temperature_min_c=3.0,
        precipitation_mm=0.0,
        precipitation_probability=0,
        wind_gusts_kmh=10.0,
        humidity_min_pct=20.0,
        weather_code=0,
        dew_point_min_c=-6.5,
    )
    html = client_capital.get(f"/clima/dia/{d.date}/").content.decode()
    assert "helada negra" in html
    assert ADVICE in html
