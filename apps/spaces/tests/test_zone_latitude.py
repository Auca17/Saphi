"""Shade latitude follows the user's zone, not a hardcoded Mendoza default."""

import pytest

from apps.spaces.engine import to_rules_space
from apps.spaces.models import Space
from apps.waitlist.models import Zone
from apps.weather.services import ZONE_COORDS
from saphi_rules.types import MENDOZA_LATITUDE

pytestmark = pytest.mark.django_db


def _space(user):
    return Space.objects.create(user=user, name="Patio", width_cm=400, length_cm=300)


def test_zone_latitude_reaches_the_rules_space(django_user_model):
    user = django_user_model.objects.create_user("sur@example.com", zone=Zone.SAN_RAFAEL)
    rules_space = to_rules_space(_space(user))
    assert rules_space.latitude == ZONE_COORDS[Zone.SAN_RAFAEL][0]
    assert rules_space.latitude != MENDOZA_LATITUDE


def test_missing_zone_keeps_the_mendoza_default(django_user_model):
    user = django_user_model.objects.create_user("sin-zona@example.com", zone=None)
    assert to_rules_space(_space(user)).latitude == MENDOZA_LATITUDE


def test_otra_keeps_the_mendoza_default(django_user_model):
    user = django_user_model.objects.create_user("otra@example.com", zone=Zone.OTRA)
    assert to_rules_space(_space(user)).latitude == MENDOZA_LATITUDE
