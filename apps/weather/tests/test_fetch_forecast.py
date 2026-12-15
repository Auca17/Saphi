"""fetch_forecast command and forecast persistence — recorded fixtures, no network."""

import json
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.waitlist.models import Signup, Zone
from apps.weather import services
from apps.weather.models import Forecast

pytestmark = pytest.mark.django_db

FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "open_meteo.json").read_text(encoding="utf-8")
)


def recording_fetch(payload=None, fail_zones=()):
    """A fetch_json replacement that records URLs and fails on chosen zones."""
    calls = []

    def _fetch(url):
        calls.append(url)
        for zone in fail_zones:
            lat, lon = services.ZONE_COORDS[zone]
            if f"latitude={lat}" in url and f"longitude={lon}" in url:
                raise TimeoutError("network down")
        return payload if payload is not None else FIXTURE

    return _fetch, calls


class TestForecastUrl:
    def test_exact_daily_params_timezone_days(self):
        url = services.forecast_url(Zone.CAPITAL)
        assert (
            "daily=temperature_2m_max,temperature_2m_min,precipitation_sum,"
            "precipitation_probability_max,wind_gusts_10m_max,"
            "relative_humidity_2m_min,weather_code,relative_humidity_2m_max,"
            "et0_fao_evapotranspiration" in url
        )
        assert "timezone=America%2FArgentina%2FMendoza" in url
        assert "forecast_days=5" in url
        assert "latitude=-32.89" in url and "longitude=-68.84" in url

    def test_every_zone_has_rounded_mendoza_coords(self):
        for zone in Zone:
            lat, lon = services.ZONE_COORDS[zone]
            assert lat == round(lat, 2) and lon == round(lon, 2)
            assert -35.2 < lat < -32.2  # inside Mendoza province
            assert -70.2 < lon < -66.5


class TestRefreshZone:
    def test_creates_five_days(self, monkeypatch):
        fetch, _ = recording_fetch()
        monkeypatch.setattr(services, "fetch_json", fetch)
        count = services.refresh_zone(Zone.CAPITAL)
        assert count == 5
        assert Forecast.objects.filter(zone="capital").count() == 5
        day = Forecast.objects.get(zone="capital", date="2026-12-12")
        assert day.weather_code == 96
        assert day.precipitation_mm == 12.0
        assert day.fetched_at is not None

    def test_upsert_is_idempotent(self, monkeypatch):
        fetch, _ = recording_fetch()
        monkeypatch.setattr(services, "fetch_json", fetch)
        services.refresh_zone(Zone.CAPITAL)
        services.refresh_zone(Zone.CAPITAL)
        assert Forecast.objects.filter(zone="capital").count() == 5
        # A second fetch updates values instead of duplicating rows.
        changed = json.loads(json.dumps(FIXTURE))
        changed["daily"]["temperature_2m_max"][0] = 99.9
        monkeypatch.setattr(services, "fetch_json", recording_fetch(payload=changed)[0])
        services.refresh_zone(Zone.CAPITAL)
        assert Forecast.objects.filter(zone="capital").count() == 5
        assert Forecast.objects.get(zone="capital", date="2026-12-10").temperature_max_c == 99.9


class TestFetchForecastCommand:
    def test_fetches_each_zone_in_use(self, monkeypatch):
        fetch, calls = recording_fetch()
        monkeypatch.setattr(services, "fetch_json", fetch)
        monkeypatch.setattr(services, "zones_in_use", lambda: [Zone.CAPITAL, Zone.SAN_RAFAEL])
        call_command("fetch_forecast")
        assert len(calls) == 2
        assert Forecast.objects.filter(zone="capital").count() == 5
        assert Forecast.objects.filter(zone="san_rafael").count() == 5

    def test_partial_failure_keeps_last_good_and_exits_zero(self, monkeypatch):
        # Stale rows for san_rafael must survive its failed fetch.
        Forecast.objects.create(
            zone="san_rafael",
            date="2026-01-01",
            temperature_max_c=25,
            temperature_min_c=10,
            precipitation_mm=0,
            wind_gusts_kmh=10,
            humidity_min_pct=50,
            weather_code=0,
        )
        fetch, _ = recording_fetch(fail_zones=(Zone.SAN_RAFAEL,))
        monkeypatch.setattr(services, "fetch_json", fetch)
        monkeypatch.setattr(services, "zones_in_use", lambda: [Zone.CAPITAL, Zone.SAN_RAFAEL])
        call_command("fetch_forecast")  # does not raise
        assert Forecast.objects.filter(zone="capital").count() == 5
        assert Forecast.objects.filter(zone="san_rafael").count() == 1  # last good kept

    def test_nonzero_exit_only_when_every_zone_fails(self, monkeypatch):
        fetch, _ = recording_fetch(fail_zones=(Zone.CAPITAL, Zone.SAN_RAFAEL))
        monkeypatch.setattr(services, "fetch_json", fetch)
        monkeypatch.setattr(services, "zones_in_use", lambda: [Zone.CAPITAL, Zone.SAN_RAFAEL])
        with pytest.raises(CommandError):
            call_command("fetch_forecast")


class TestZonesInUse:
    def test_defaults_to_capital_when_nobody_has_a_zone(self):
        assert services.zones_in_use() == [Zone.CAPITAL]

    def test_collects_user_and_signup_zones(self, django_user_model):
        django_user_model.objects.create_user("ana@example.com", zone="maipu")
        Signup.objects.create(
            name="Ana",
            whatsapp="+5492615550000",
            zone="tunuyan",
            space_type="patio",
            consent_at=timezone.now(),
        )
        zones = services.zones_in_use()
        assert Zone.MAIPU in zones and Zone.TUNUYAN in zones


class TestHttpLayer:
    def test_retries_then_gives_up(self, monkeypatch):
        attempts = []

        def _boom(url, timeout):
            attempts.append(1)
            raise TimeoutError()

        monkeypatch.setattr(services, "_open", _boom)
        monkeypatch.setattr(services, "_backoff", lambda attempt: None)
        with pytest.raises(TimeoutError):
            services.fetch_json("https://example.test/x")
        assert len(attempts) == services.FETCH_ATTEMPTS
