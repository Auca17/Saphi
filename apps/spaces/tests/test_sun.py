"""Sun payload: the client needs latitude + day-of-year to place shadows
by real sun direction (azimuth/elevation per hour), not just noon height."""

import pytest

from apps.spaces.engine import sun_dict
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user("sol@example.com")


def test_sun_dict_carries_position_inputs(user):
    space = Space.objects.create(user=user, name="Patio", width_cm=400, length_cm=600)
    d = sun_dict(space)
    assert -90 <= d["latitude"] <= 90, "client needs effective latitude"
    assert 1 <= d["day_of_year"] <= 366, "client needs the season's day-of-year"
    assert d["hemisphere"] == "south"  # Mendoza default
