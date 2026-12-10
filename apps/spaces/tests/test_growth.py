"""Growth-stage heuristic tests (S4): brote → crecimiento → flor → cosecha."""

from datetime import date, timedelta

import pytest

from apps.catalog.models import Plant
from apps.spaces.growth import growth_stage

pytestmark = pytest.mark.django_db

TODAY = date(2026, 12, 10)


def ago(days):
    return TODAY - timedelta(days=days)


class TestHarvestPlants:
    """Annuals with days-to-harvest progress toward the earliest day."""

    def test_no_date_shows_mature(self):
        tomato = Plant.objects.get(slug="tomate")
        assert growth_stage(tomato, None, today=TODAY) == "fruto"

    def test_just_planted_is_brote(self):
        tomato = Plant.objects.get(slug="tomate")  # days: 70–85
        assert growth_stage(tomato, TODAY, today=TODAY) == "brote"
        assert growth_stage(tomato, ago(17), today=TODAY) == "brote"  # < 25% of 70

    def test_mid_growth(self):
        tomato = Plant.objects.get(slug="tomate")
        assert growth_stage(tomato, ago(45), today=TODAY) == "crecimiento"  # ~64%

    def test_flower_near_harvest(self):
        tomato = Plant.objects.get(slug="tomate")
        assert growth_stage(tomato, ago(60), today=TODAY) == "flor"  # ~86%

    def test_ready_at_first_harvest_day(self):
        tomato = Plant.objects.get(slug="tomate")
        assert growth_stage(tomato, ago(70), today=TODAY) == "fruto"
        assert growth_stage(tomato, ago(120), today=TODAY) == "fruto"


class TestOrnamentals:
    """Perennials have no harvest window: fixed age thresholds."""

    def test_thresholds(self):
        lavender = Plant.objects.get(slug="lavanda")
        assert growth_stage(lavender, ago(10), today=TODAY) == "brote"
        assert growth_stage(lavender, ago(30), today=TODAY) == "crecimiento"
        assert growth_stage(lavender, ago(120), today=TODAY) == "flor"
        assert growth_stage(lavender, ago(300), today=TODAY) == "fruto"

    def test_no_date_shows_mature(self):
        lavender = Plant.objects.get(slug="lavanda")
        assert growth_stage(lavender, None, today=TODAY) == "fruto"
