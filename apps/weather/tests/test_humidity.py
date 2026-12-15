"""Air humidity on the day sheet, in plain words (demo-v4 S6)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.waitlist.models import Zone
from apps.weather import services
from apps.weather.models import Forecast

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


def mkday(offset=1, **kw):
    base = {
        "zone": "capital",
        "date": TODAY + timedelta(days=offset),
        "temperature_max_c": 30.0,
        "temperature_min_c": 15.0,
        "precipitation_mm": 0.0,
        "precipitation_probability": 5,
        "wind_gusts_kmh": 15.0,
        "humidity_min_pct": 18.0,
        "humidity_max_pct": 52.0,
        "weather_code": 1,
    }
    return Forecast.objects.create(**{**base, **kw})


@pytest.fixture
def client_capital(client, django_user_model):
    user = django_user_model.objects.create_user(
        "vecina@example.com", onboarding="done", zone="capital"
    )
    client.force_login(user)
    return client


def test_forecast_url_asks_for_max_humidity_too():
    assert "relative_humidity_2m_max" in services.forecast_url(Zone.CAPITAL)


def test_parse_keeps_max_humidity_and_tolerates_its_absence():
    payload = {
        "daily": {
            "time": ["2026-12-16"],
            "temperature_2m_max": [30],
            "temperature_2m_min": [15],
            "precipitation_sum": [0],
            "precipitation_probability_max": [5],
            "wind_gusts_10m_max": [20],
            "relative_humidity_2m_min": [18],
            "relative_humidity_2m_max": [52],
            "weather_code": [1],
        }
    }
    assert services.parse_daily(payload)[0]["humidity_max_pct"] == 52
    del payload["daily"]["relative_humidity_2m_max"]
    assert services.parse_daily(payload)[0]["humidity_max_pct"] is None


@pytest.mark.parametrize(
    ("low", "label"),
    [(15, "Aire muy seco"), (30, "Aire seco"), (55, "Aire húmedo")],
)
def test_humidity_note_in_plain_words(low, label):
    note = services.humidity_note(mkday(humidity_min_pct=low))
    assert note["label"] == label
    assert note["tip"]


def test_day_sheet_shows_humidity_range_and_tip(client_capital):
    d = mkday()
    html = client_capital.get(f"/clima/dia/{d.date}/").content.decode()
    assert "Humedad del aire" in html
    assert "18–52%" in html
    assert "Aire muy seco" in html
    assert "regá temprano" in html


def test_day_sheet_without_max_shows_only_the_low(client_capital):
    d = mkday(humidity_max_pct=None, humidity_min_pct=33)
    html = client_capital.get(f"/clima/dia/{d.date}/").content.decode()
    assert "mín. 33%" in html
    assert "Aire seco" in html
