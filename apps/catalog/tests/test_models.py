"""Catalog models: Plant, PairRelation, GlossaryTerm."""

import pytest
from django.db import IntegrityError

from apps.catalog.models import GlossaryTerm, PairRelation, Plant

pytestmark = pytest.mark.django_db


_seq = 0


def make_plant(**overrides):
    global _seq
    _seq += 1
    defaults = {
        "name": f"Planta {_seq}",
        "slug": f"planta-{_seq}",
        "name_en": f"Plant {_seq}",
        "scientific_name": f"Planta testensis {_seq}",
        "family": "Lamiaceae",
        "kind": Plant.Kind.GARDEN,
        "g": Plant.Gender.F,
        "height_cm_min": 60,
        "height_cm_max": 60,
        "spread_x_cm_min": 60,
        "spread_x_cm_max": 60,
        "spread_y_cm_min": 60,
        "spread_y_cm_max": 60,
        "spacing_cm": 60,
        "sun": Plant.Sun.FULL,
        "water": 2,
        "ph_min": "6.5",
        "ph_max": "8.0",
        "lifecycle": Plant.Lifecycle.PERENNIAL,
        "rarity": 1,
        "color": "#8A78B8",
        "root_type": Plant.RootType.FIBROUS,
        "root_depth_cm_min": 30,
        "root_depth_cm_max": 60,
        "root_spread_cm_min": 30,
        "root_spread_cm_max": 45,
    }
    return Plant.objects.create(**(defaults | overrides))


class TestPlant:
    def test_creates_with_prototype_fields(self):
        plant = make_plant()
        assert plant.kind == "garden"
        assert plant.water == 2
        assert plant.sowing_months == []
        assert plant.traits == []
        assert plant.sources == {}
        assert plant.flags == {
            "invasive": False,
            "invasive_ar": False,
            "allelopathic": False,
            "pollinator": False,
            "native": False,
        }

    def test_scientific_name_is_unique(self):
        make_plant(scientific_name="Duplicata unica")
        with pytest.raises(IntegrityError):
            make_plant(scientific_name="Duplicata unica")

    def test_str_shows_common_and_scientific_name(self):
        plant = make_plant(name="Lavanda", scientific_name="Lavandula testensis")
        assert str(plant) == "Lavanda (Lavandula testensis)"

    def test_root_system_fields(self):
        plant = make_plant(root_type=Plant.RootType.TAPROOT)
        assert plant.root_type == "pivotante"
        assert plant.get_root_type_display() == "Raíz pivotante"
        assert plant.root_depth_cm_min == 30
        assert plant.root_depth_cm_max == 60

    def test_harvest_fields_optional(self):
        plant = make_plant(
            days_to_harvest_min=70,
            days_to_harvest_max=85,
            sowing_months=[8, 9, 10, 11],
        )
        assert plant.days_to_harvest_min == 70
        assert plant.sowing_months == [8, 9, 10, 11]


class TestPairRelation:
    def test_unordered_pair_is_unique(self):
        a = make_plant(slug="a", scientific_name="Plant a")
        b = make_plant(slug="b", scientific_name="Plant b")
        PairRelation.objects.create(
            plant_a=a, plant_b=b, kind="good", reason="x", confidence="traditional"
        )
        with pytest.raises(IntegrityError):
            PairRelation.objects.create(
                plant_a=b, plant_b=a, kind="bad", reason="y", confidence="documented"
            )

    def test_stores_pair_in_canonical_order(self):
        a = make_plant(slug="a", scientific_name="Plant a")
        b = make_plant(slug="b", scientific_name="Plant b")
        hi, lo = (a, b) if a.pk > b.pk else (b, a)
        rel = PairRelation.objects.create(
            plant_a=hi, plant_b=lo, kind="good", reason="x", confidence="documented"
        )
        assert rel.plant_a_id == lo.pk
        assert rel.plant_b_id == hi.pk

    def test_pair_with_itself_is_rejected(self):
        a = make_plant()
        with pytest.raises(IntegrityError):
            PairRelation.objects.create(
                plant_a=a, plant_b=a, kind="bad", reason="x", confidence="documented"
            )


class TestGlossaryTerm:
    def test_creates_with_required_fields(self):
        term = GlossaryTerm.objects.create(
            term="Zonda test",
            slug="zonda-test",
            short_definition="Viento caliente y seco que baja de la cordillera.",
            explanation="En Mendoza puede aparecer en cualquier época...",
            category=GlossaryTerm.Category.CLIMA,
        )
        assert term.category == "clima"
        assert str(term) == "Zonda test"

    def test_short_definition_is_limited_to_200_chars(self):
        term = GlossaryTerm(
            term="x",
            slug="x",
            short_definition="x" * 201,
            explanation="e",
            category="app",
        )
        with pytest.raises(Exception):  # noqa: B017 — validation error expected
            term.full_clean()

    def test_related_terms_and_plants(self):
        a = GlossaryTerm.objects.create(
            term="Suelo alcalino test",
            slug="suelo-alcalino-test",
            short_definition="s",
            explanation="e",
            category="suelo",
        )
        b = GlossaryTerm.objects.create(
            term="pH test",
            slug="ph-test",
            short_definition="s",
            explanation="e",
            category="suelo",
        )
        plant = make_plant()
        a.related_terms.add(b)
        a.related_plants.add(plant)
        assert list(a.related_terms.all()) == [b]
        assert list(b.related_terms.all()) == [a]  # symmetrical
        assert list(a.related_plants.all()) == [plant]
