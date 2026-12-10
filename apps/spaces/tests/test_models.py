"""Space and Placement model tests."""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from apps.catalog.models import Plant
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user("ana@example.com")


@pytest.fixture
def space(user):
    return Space.objects.create(user=user, name="Frente de casa", width_cm=400, length_cm=600)


class TestSpace:
    def test_belongs_to_user(self, space, user):
        assert space.user == user
        assert space in user.spaces.all()

    def test_defaults(self, space):
        assert space.kind == Space.Kind.GARDEN
        assert space.cell_size_cm == 10
        assert space.orientation_deg == 0
        assert space.irrigation == Space.Irrigation.MANGUERA
        assert space.season == Space.Season.TODAY
        assert space.depth_cm is None

    def test_kind_choices(self, user):
        harvest = Space.objects.create(
            user=user, name="Cantero", kind="harvest", width_cm=120, length_cm=300
        )
        assert harvest.kind == Space.Kind.HARVEST


class TestPlacement:
    def test_defaults_from_plant(self, space):
        plant = Plant.objects.get(slug="lavanda")
        p = Placement.objects.create(space=space, plant=plant, x_cm=200, y_cm=150)
        assert p.spread_x_cm is None  # falls back to the catalog adult size
        assert p.sx == plant.spread_x_cm_max
        assert p.sy == plant.spread_y_cm_max
        assert p.h == plant.height_cm_max
        assert p.potted is False
        assert p.count is None

    def test_overrides_and_pot(self, space):
        plant = Plant.objects.get(slug="romero")
        p = Placement.objects.create(
            space=space,
            plant=plant,
            x_cm=90,
            y_cm=175,
            spread_x_cm=60,
            spread_y_cm=60,
            height_cm=80,
            pot_diameter_cm=45,
        )
        assert (p.sx, p.sy, p.h) == (60, 60, 80)
        assert p.potted is True

    def test_space_required(self, user):
        plant = Plant.objects.get(slug="lavanda")
        with pytest.raises(IntegrityError):
            Placement.objects.create(space_id=None, plant=plant, x_cm=1, y_cm=1)

    def test_deleting_space_removes_placements(self, space):
        plant = Plant.objects.get(slug="lavanda")
        Placement.objects.create(space=space, plant=plant, x_cm=10, y_cm=10)
        space.delete()
        assert Placement.objects.count() == 0
