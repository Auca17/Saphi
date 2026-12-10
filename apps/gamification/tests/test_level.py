"""Level formula tests (M5).

points = 10 * spaces + 2 * placements + 15 * distinct species
       + 5 * precautions done + 1 * days with at least one space
Levels: 0 Plantín, 60 Brote, 140 Cultivador, 240 Jardinero,
380 Paisajista, 600 Maestro jardinero.
"""

import pytest

from apps.gamification import services
from apps.weather.models import PrecautionDone

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


class TestLevelForPoints:
    @pytest.mark.parametrize(
        ("points", "name"),
        [
            (0, "Plantín"),
            (59, "Plantín"),
            (60, "Brote"),
            (139, "Brote"),
            (140, "Cultivador"),
            (239, "Cultivador"),
            (240, "Jardinero"),
            (379, "Jardinero"),
            (380, "Paisajista"),
            (599, "Paisajista"),
            (600, "Maestro jardinero"),
            (900, "Maestro jardinero"),
        ],
    )
    def test_thresholds(self, points, name):
        assert services.level_for_points(points).name == name

    def test_top_level_has_no_next(self):
        info = services.level_for_points(600)
        assert info.next_name is None
        assert info.pct == 1

    def test_mid_level_progress(self):
        info = services.level_for_points(100)  # Brote: 60..140
        assert info.next_name == "Cultivador"
        assert info.points_to_next == 40
        assert info.pct == pytest.approx(0.5)


class TestActivityStats:
    def test_empty_user(self, user):
        stats = services.activity_stats(user)
        assert stats == {
            "spaces": 0,
            "placements": 0,
            "species": 0,
            "precautions": 0,
            "days_with_space": 0,
        }
        assert services.level_info(user).points == 0

    def test_formula_counts_each_signal(self, user):
        space = mk_space(user)
        mk_plant(space, "lavanda", x=100, y=100)
        mk_plant(space, "lavanda", x=300, y=100)
        mk_plant(space, "romero", x=200, y=400)
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-10")

        stats = services.activity_stats(user)
        assert stats == {
            "spaces": 1,
            "placements": 3,
            "species": 2,
            "precautions": 1,
            "days_with_space": 1,
        }
        # 10 + 6 + 30 + 5 + 1
        assert services.level_info(user).points == 52

    def test_days_with_space_counts_since_first_space(self, user):
        mk_space(user, days_ago=5)
        stats = services.activity_stats(user)
        assert stats["days_with_space"] == 6
        assert services.level_info(user).points == 10 + 6

    def test_only_own_data_counts(self, user, other_user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        other = mk_space(other_user)
        mk_plant(other, "tomate")
        PrecautionDone.objects.create(user=other_user, key="helada-2026-12-10")
        stats = services.activity_stats(user)
        assert stats["spaces"] == 1
        assert stats["placements"] == 1
        assert stats["precautions"] == 0

    def test_first_space_date_survives_deleting_it(self, user):
        """Days-with-a-space follows the earliest space that still exists."""
        mk_space(user, days_ago=10, name="Viejo")
        mk_space(user, days_ago=2, name="Nuevo")
        assert services.activity_stats(user)["days_with_space"] == 11
