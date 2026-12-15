"""demo-v4 plant data: sun hours, afternoon shade, acid soil, toxicity,
allelopathy reach, root distance from walls and "how to make it work here".

Migration 0006 fills these for every species seeded before demo-v4; the
values come from ../investigacion-v4.md (only data marked alta/media is
stated as fact, the rest is flagged as approximate in ``sources``).
"""

import pytest

from apps.catalog.models import Plant
from apps.catalog.rules_adapter import plant_spec

pytestmark = pytest.mark.django_db


def plant(slug):
    return Plant.objects.get(slug=slug)


class TestSunHours:
    def test_every_species_has_sun_hours(self):
        for p in Plant.objects.all():
            assert p.sun_hours_min is not None, p.name
            assert p.sun_hours_ideal is not None, p.name
            assert 0 < p.sun_hours_min <= p.sun_hours_ideal <= 12, p.name
            assert "sun_hours" in p.sources, p.name

    def test_fruiting_crops_need_full_sun(self):
        s = plant_spec(plant("tomate"))
        assert (s.sun_hours_min, s.sun_hours_ideal) == (6, 8)

    def test_leafy_crops_get_by_with_part_sun(self):
        s = plant_spec(plant("lechuga"))
        assert (s.sun_hours_min, s.sun_hours_ideal) == (3, 6)
        assert plant_spec(plant("menta")).sun_hours_min == 2

    def test_afternoon_shade_helps_the_heat_sensitive_ones(self):
        for slug in ("lechuga", "frutilla", "perejil", "hortensia", "azalea", "acelga"):
            assert plant(slug).afternoon_shade_helps, slug
        assert not plant("tomate").afternoon_shade_helps


class TestAcidSoil:
    def test_acid_lovers_reuse_the_ph_range(self):
        """No new field: an acid-loving plant is one the alkaline-soil rule
        already flags (pH max under 6.6)."""
        assert plant("azalea").needs_acid_soil
        assert plant("hortensia").needs_acid_soil
        assert not plant("tomate").needs_acid_soil
        assert not plant("jarilla").needs_acid_soil


class TestToxicity:
    def test_azalea_is_toxic_for_kids_and_pets(self):
        a = plant("azalea")
        assert a.toxic_people and a.toxic_pets
        assert a.toxicity_note

    def test_hydrangea_is_for_pets(self):
        p = plant("hortensia")
        assert p.toxic_pets and not p.toxic_people
        assert p.toxicity_note

    def test_tomato_and_eggplant_leaves_are_a_note(self):
        # demo-v5 S8: plants we eat name the toxic part without a flag
        for slug in ("tomate", "berenjena"):
            p = plant(slug)
            assert not p.toxic_pets and not p.toxic_people, slug
            assert p.toxicity_note, slug

    def test_plain_food_plants_are_not_flagged(self):
        for slug in ("lechuga", "zanahoria", "albahaca"):
            p = plant(slug)
            assert not p.toxic_people and not p.toxic_pets, slug


class TestAllelopathyData:
    def test_walnut_sensitive_crops(self):
        for slug in ("tomate", "morron", "aji", "berenjena", "frutilla", "azalea"):
            assert plant(slug).allelopathy_sensitive, slug
        for slug in ("zanahoria", "maiz", "cebolla", "zapallo", "chaucha"):
            assert not plant(slug).allelopathy_sensitive, slug

    def test_sensitivity_reaches_the_rules(self):
        assert plant_spec(plant("tomate")).allelopathy_sensitive is True
        assert plant_spec(plant("hinojo")).allelopathy_radius_cm is None


class TestLocalFit:
    def test_strawberry_is_possible_with_conditions(self):
        f = plant("frutilla")
        assert f.local_fit == Plant.LocalFit.CONDITIONS
        tips = " ".join(f.local_tips)
        for needle in ("maceta", "4 a 6 h", "35", "goteo", "mulch", "febrero", "sal"):
            assert needle in tips, needle

    def test_acid_lovers_get_the_pot_advice(self):
        for slug in ("azalea", "hortensia"):
            p = plant(slug)
            assert p.local_fit == Plant.LocalFit.CONDITIONS
            assert any("sustrato ácido" in t for t in p.local_tips), slug

    def test_easy_plants_need_no_block(self):
        assert plant("jarilla").local_fit == ""
        assert plant("jarilla").local_tips == []


class TestRootsNearWalls:
    def test_aguaribay_keeps_away_from_walls(self):
        a = plant("aguaribay")
        assert a.keep_from_walls_cm == 500
        assert "walls" in a.sources

    def test_small_plants_have_no_wall_distance(self):
        assert plant("lavanda").keep_from_walls_cm is None
