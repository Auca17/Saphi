"""How much water the soil loses today, in plain words (ET0 on the day sheet)."""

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


def _payload(**extra_daily):
    daily = {
        "time": ["2026-12-16"],
        "temperature_2m_max": [30],
        "temperature_2m_min": [15],
        "precipitation_sum": [0],
        "precipitation_probability_max": [5],
        "wind_gusts_10m_max": [20],
        "relative_humidity_2m_min": [18],
        "weather_code": [1],
    }
    daily.update(extra_daily)
    return {"daily": daily}


@pytest.fixture
def client_capital(client, django_user_model):
    user = django_user_model.objects.create_user(
        "vecina@example.com", onboarding="done", zone="capital"
    )
    client.force_login(user)
    return client


def test_forecast_url_asks_for_et0():
    assert "et0_fao_evapotranspiration" in services.forecast_url(Zone.CAPITAL)


def test_parse_keeps_et0_and_tolerates_its_absence():
    with_et0 = _payload(et0_fao_evapotranspiration=[7.4])
    assert services.parse_daily(with_et0)[0]["et0_mm"] == 7.4
    assert services.parse_daily(_payload())[0]["et0_mm"] is None


@pytest.mark.parametrize(
    ("mm", "label"),
    [
        (2.9, "La tierra pierde poca agua"),
        (3, "Pierde agua normal"),
        (6, "Pierde agua normal"),
        (6.1, "Pierde mucha agua: revisá la tierra a la tarde"),
    ],
)
def test_watering_note_bands(mm, label):
    note = services.watering_note(mkday(et0_mm=mm))
    assert note["label"] == label
    assert note["tip"]


def test_watering_note_missing_is_empty():
    assert services.watering_note(mkday(et0_mm=None)) == {}


def test_day_sheet_shows_water_loss(client_capital):
    d = mkday(et0_mm=7.4)
    html = client_capital.get(f"/clima/dia/{d.date}/").content.decode()
    assert "Agua que pierde la tierra" in html
    assert "Pierde mucha agua: revisá la tierra a la tarde" in html


def test_day_sheet_hides_water_loss_when_missing(client_capital):
    d = mkday(et0_mm=None)
    html = client_capital.get(f"/clima/dia/{d.date}/").content.decode()
    assert "Agua que pierde la tierra" not in html
    assert "Pierde mucha agua" not in html
