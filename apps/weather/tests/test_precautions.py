"""Trait precautions (S3) — copy ported from the prototype, never 'skip watering'."""

import re
from datetime import date, timedelta
from types import SimpleNamespace as NS

from apps.weather.services import UserPlant, precautions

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


def week(per_day=None):
    """Five calm days, each optionally overridden by per_day[index] kwargs."""
    per_day = per_day or {}
    return [day(i, **per_day.get(i, {})) for i in range(5)]


def plant(**kw):
    return UserPlant(key="x", name="X", **kw)


class TestPrecautions:
    def test_granizo_covers_harvest_and_softleaf(self):
        plants = [
            plant(traits=(), harvest_space=True),
            plant(traits=("softLeaf",), harvest_space=False),
            plant(traits=(), harvest_space=False),
        ]
        out = precautions(week({1: {"weather_code": 96}}), plants)
        kinds = [p.kind for p in out]
        assert "granizo" in kinds
        assert "Cubrí la huerta" in out[kinds.index("granizo")].title

    def test_granizo_needs_a_matching_plant(self):
        out = precautions(week({1: {"weather_code": 96}}), [])
        assert all(p.kind != "granizo" for p in out)

    def test_zonda_always_advises_pots_and_early_water(self):
        out = precautions(
            week({1: {"temperature_max_c": 35, "wind_gusts_kmh": 55, "humidity_min_pct": 12}}),
            [],
        )
        zonda = next(p for p in out if p.kind == "zonda")
        assert "Regá temprano" in zonda.title and "maceta" in zonda.title

    def test_lluvia_lifts_low_fruit(self):
        plants = [plant(traits=("lowFruit",))]
        out = precautions(week({2: {"precipitation_mm": 22}}), plants)
        low = next(p for p in out if p.kind == "lluvia-frutos")
        assert "frutos del suelo" in low.title

    def test_lluvia_without_lowfruit_plants(self):
        out = precautions(week({2: {"precipitation_mm": 22}}), [plant(traits=())])
        assert all(p.kind != "lluvia-frutos" for p in out)

    def test_wet_week_tones_down_watering_without_stopping_it(self):
        days = week({2: {"precipitation_mm": 15}, 3: {"precipitation_mm": 8}})
        out = precautions(days, [])
        water = next(p for p in out if p.kind == "lluvia-riego")
        assert "Regá menos" in water.title
        # It tells you to check the soil — never to skip watering blindly.
        assert "tocá la tierra" in water.text

    def test_calor_protects_heat_sensitive(self):
        plants = [plant(traits=("heatBolt",))]
        out = precautions(week({1: {"temperature_max_c": 34}}), plants)
        heat = next(p for p in out if p.kind == "calor")
        assert "calor" in heat.title.lower()

    def test_calor_skipped_when_zonda_covers_it(self):
        plants = [plant(traits=("heatBolt",))]
        out = precautions(
            week({1: {"temperature_max_c": 35, "wind_gusts_kmh": 55, "humidity_min_pct": 12}}),
            plants,
        )
        assert all(p.kind != "calor" for p in out)

    def test_helada_covers_frost_tender(self):
        plants = [plant(traits=("frostTender",))]
        out = precautions(week({4: {"temperature_min_c": 1.8}}), plants)
        frost = next(p for p in out if p.kind == "helada")
        assert "Tapá las plantas sensibles" in frost.title

    def test_helada_without_tender_plants(self):
        out = precautions(week({4: {"temperature_min_c": 1.8}}), [])
        assert all(p.kind != "helada" for p in out)

    def test_keys_carry_the_target_date(self):
        out = precautions(week({2: {"weather_code": 99}}), [plant(traits=(), harvest_space=True)])
        assert out[0].key == "granizo-2026-12-12"


FORBIDDEN = re.compile(r"no\s+riegues|salt[aeá].{0,4}riego|dej[áa].{0,6}regar", re.I)


class TestNoSkipWatering:
    """S3: without a soil sensor Saphi never says 'skip watering'."""

    def test_no_precaution_says_dont_water(self):
        scenarios = [
            week({1: {"weather_code": 96}}),
            week({1: {"temperature_max_c": 35, "wind_gusts_kmh": 55, "humidity_min_pct": 10}}),
            week({2: {"precipitation_mm": 25}, 3: {"precipitation_mm": 10}}),
            week({4: {"temperature_min_c": 0.5}}),
        ]
        plants = [
            plant(
                traits=("lowFruit", "heatBolt", "frostTender", "softLeaf"),
                potted=True,
                harvest_space=True,
            )
        ]
        for days in scenarios:
            for p in precautions(days, plants):
                assert not FORBIDDEN.search(p.title), p.title
                assert not FORBIDDEN.search(p.text), p.text
                assert not FORBIDDEN.search(p.short), p.short

    def test_generic_alert_advice_never_says_dont_water(self):
        from apps.weather.services import ALERT_GENERIC, ALERT_SEVERITY

        assert set(ALERT_GENERIC) == set(ALERT_SEVERITY)
        for text in ALERT_GENERIC.values():
            assert not FORBIDDEN.search(text), text
