"""Alert rules (S2) — one test per rule plus boundary values."""

from datetime import date, timedelta
from types import SimpleNamespace as NS

import pytest

from apps.weather.services import alerts_for_day

TODAY = date(2026, 12, 10)


def day(i, **kw):
    """A forecast day `i` days after TODAY with calm defaults."""
    base = {
        "date": TODAY + timedelta(days=i),
        "temperature_max_c": 25.0,
        "temperature_min_c": 10.0,
        "precipitation_mm": 0.0,
        "precipitation_probability": 10,
        "wind_gusts_kmh": 15.0,
        "humidity_min_pct": 50.0,
        "weather_code": 1,
    }
    return NS(**{**base, **kw})


class TestGranizo:
    @pytest.mark.parametrize("code", [96, 99])
    def test_hail_codes(self, code):
        assert "granizo" in alerts_for_day(day(0, weather_code=code))

    def test_plain_thunderstorm_is_not_hail(self):
        assert "granizo" not in alerts_for_day(day(0, weather_code=95))


class TestHelada:
    def test_boundary_two_degrees(self):
        assert "helada" in alerts_for_day(day(0, temperature_min_c=2.0))

    def test_just_above_two_is_calm(self):
        assert "helada" not in alerts_for_day(day(0, temperature_min_c=2.01))


class TestZonda:
    def test_full_heuristic(self):
        alerts = alerts_for_day(
            day(0, temperature_max_c=32.0, wind_gusts_kmh=45.0, humidity_min_pct=20.0)
        )
        assert "zonda" in alerts

    @pytest.mark.parametrize(
        "kw",
        [
            {"temperature_max_c": 31.9},  # too cool
            {"wind_gusts_kmh": 44.9},  # too calm
            {"humidity_min_pct": 20.1},  # too humid
        ],
    )
    def test_boundary_misses(self, kw):
        base = {"temperature_max_c": 32.0, "wind_gusts_kmh": 45.0, "humidity_min_pct": 20.0}
        assert "zonda" not in alerts_for_day(day(0, **{**base, **kw}))


class TestCalor:
    def test_hot_without_zonda(self):
        assert "calor" in alerts_for_day(day(0, temperature_max_c=34.0, humidity_min_pct=50.0))

    def test_boundary_32_degrees(self):
        assert "calor" in alerts_for_day(day(0, temperature_max_c=32.0, humidity_min_pct=50.0))

    def test_just_below_32_is_calm(self):
        assert "calor" not in alerts_for_day(day(0, temperature_max_c=31.9))

    def test_zonda_day_is_never_calor(self):
        alerts = alerts_for_day(
            day(0, temperature_max_c=35.0, wind_gusts_kmh=50.0, humidity_min_pct=10.0)
        )
        assert "zonda" in alerts and "calor" not in alerts


class TestLluvia:
    def test_boundary_20mm(self):
        assert "lluvia" in alerts_for_day(day(0, precipitation_mm=20.0))

    def test_just_below_20_is_calm(self):
        assert "lluvia" not in alerts_for_day(day(0, precipitation_mm=19.9))


class TestAlertOrder:
    def test_granizo_wins_over_lluvia(self):
        alerts = alerts_for_day(day(0, weather_code=99, precipitation_mm=25.0))
        assert alerts[0] == "granizo" and "lluvia" in alerts
