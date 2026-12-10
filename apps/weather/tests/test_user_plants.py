"""user_plant_traits reads the user's real placements (spaces wiring)."""

import pytest

from apps.accounts.models import User
from apps.catalog.models import Plant
from apps.spaces.models import Placement, Space
from apps.weather.services import UserPlant, user_plant_traits

pytestmark = pytest.mark.django_db


def _space(user, kind="garden"):
    return Space.objects.create(user=user, name="Patio", kind=kind, width_cm=300, length_cm=400)


def test_no_spaces_means_no_plants():
    user = User.objects.create_user(email="a@example.com")
    assert user_plant_traits(user) == []


def test_returns_each_placed_plant_with_traits_pot_and_kind():
    user = User.objects.create_user(email="a@example.com")
    tomato = Plant.objects.get(scientific_name="Solanum lycopersicum")
    _space_harvest = _space(user, kind="harvest")
    Placement.objects.create(
        space=_space_harvest, plant=tomato, x_cm=50, y_cm=50, pot_diameter_cm=30
    )

    [plant] = user_plant_traits(user)

    assert plant == UserPlant(
        key=tomato.slug,
        name=tomato.name,
        traits=tuple(tomato.traits),
        potted=True,
        harvest_space=True,
    )


def test_other_users_plants_are_not_included():
    owner = User.objects.create_user(email="a@example.com")
    other = User.objects.create_user(email="b@example.com")
    Placement.objects.create(space=_space(owner), plant=Plant.objects.first(), x_cm=10, y_cm=10)
    assert user_plant_traits(other) == []
