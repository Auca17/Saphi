"""Plant collection tests (M5): placed species with count and first-planted
date; every other catalog species stays a soft silhouette."""

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.gamification import services

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


def test_empty_collection_lists_every_catalog_species(user):
    items = services.collection(user)
    assert len(items) == Plant.objects.count()
    assert all(not i.placed for i in items)


def test_placed_species_have_count_and_first_date(user):
    space = mk_space(user)
    today = timezone.localdate()
    first = mk_plant(space, "lavanda", x=100, y=100, planted_at=today - timezone.timedelta(days=9))
    mk_plant(space, "lavanda", x=300, y=100)  # second lavanda, today
    mk_plant(space, "romero", x=200, y=300)

    items = {i.plant.slug: i for i in services.collection(user)}
    lavanda = items["lavanda"]
    assert lavanda.placed
    assert lavanda.count == 2
    assert lavanda.first_planted == first.planted_at
    assert items["romero"].count == 1
    assert not items["menta"].placed
    assert items["menta"].first_planted is None


def test_count_uses_the_effective_plant_count(user):
    """Zanahoria's catalog default is 14 per patch — one patch = 14 plants."""
    space = mk_space(user)
    mk_plant(space, "zanahoria")
    mk_plant(space, "zanahoria", x=200, y=100, count=3)
    item = next(i for i in services.collection(user) if i.plant.slug == "zanahoria")
    assert item.count == 14 + 3


def test_planted_at_falls_back_to_created_at(user):
    space = mk_space(user)
    pl = mk_plant(space, "lavanda")
    item = next(i for i in services.collection(user) if i.plant.slug == "lavanda")
    assert item.first_planted == pl.created_at.date()


def test_other_users_plants_do_not_leak(user, other_user):
    mk_plant(mk_space(other_user), "lavanda")
    assert all(not i.placed for i in services.collection(user))


def test_placed_sorted_first_then_by_rarity(user):
    space = mk_space(user)
    mk_plant(space, "flechilla")  # rarity 1
    mk_plant(space, "ceibo", x=300, y=200)  # rarity 8
    items = services.collection(user)
    placed = [i for i in items if i.placed]
    assert [i.plant.slug for i in placed] == ["ceibo", "flechilla"]
    assert items.index(next(i for i in items if not i.placed)) > 1
