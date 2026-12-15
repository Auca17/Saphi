"""Tests for apps/catalog/rules_adapter.py: ORM rows -> saphi_rules specs.

The test DB already holds the 23 seeded species (migration 0002); these tests
reuse them instead of creating rows.
"""

import pytest

from apps.catalog.models import PairRelation, Plant
from apps.catalog.rules_adapter import all_pair_specs, pair_spec, plant_spec
from saphi_rules import PairSpec, Placement, Space, compute_issues


@pytest.mark.django_db
class TestPlantSpec:
    def test_maps_ranges_to_adult_max(self):
        mint = Plant.objects.get(slug="menta")
        s = plant_spec(mint)
        assert s.id == "menta"
        assert s.name == "Menta"
        assert s.gender == "f"
        # max of each range = the adult worst case (seed stores min = max)
        assert s.height_cm == mint.height_cm_max == 40
        assert s.spread_x_cm == mint.spread_x_cm_max == 60
        assert s.ph_min == 6.0 and s.ph_max == 7.5
        assert s.invasive is True
        assert s.sun == "partial"

    def test_decimal_ph_becomes_float(self):
        s = plant_spec(Plant.objects.get(slug="azalea"))
        assert isinstance(s.ph_min, float)
        assert (s.ph_min, s.ph_max) == (4.5, 6.0)

    def test_optional_fields(self):
        s = plant_spec(Plant.objects.get(slug="zanahoria"))
        assert s.days_to_harvest == (70, 80)
        assert s.default_count == 14
        assert s.sowing_months_south == (2, 3, 4, 8, 9, 10, 11)


@pytest.mark.django_db
class TestPairSpec:
    def test_maps_relation_by_slug(self):
        # seeded relation: tomato x basil, good, traditional
        rel = PairRelation.objects.get(
            plant_a__slug="tomate",
            plant_b__slug="albahaca",
        )
        ps = pair_spec(rel)
        assert ps == PairSpec(
            a_id="tomate",
            b_id="albahaca",
            kind="good",
            reason="La albahaca es una compañera tradicional del tomate y atrae polinizadores.",
            confidence="traditional",
        )

    def test_all_pair_specs(self):
        specs = all_pair_specs()
        assert len(specs) == PairRelation.objects.count() == 14
        pairs = {tuple(sorted((p.a_id, p.b_id))) for p in specs}
        assert ("albahaca", "tomate") in pairs
        assert ("frutilla", "zapallito") in pairs

    def test_end_to_end_with_engine(self):
        """An adapted spec plugged into compute_issues flags real rules."""
        mint = plant_spec(Plant.objects.get(slug="menta"))
        tomato = plant_spec(Plant.objects.get(slug="tomate"))
        space = Space(
            width_cm=400,
            length_cm=400,
            placements=(
                Placement(id="m1", plant=mint, x_cm=0, y_cm=0),
                Placement(id="t1", plant=tomato, x_cm=70, y_cm=0),
            ),
        )
        issues = compute_issues(space, [])
        assert [i.kind for i in issues] == ["invasive"]
        assert issues[0].fix == "m1"
