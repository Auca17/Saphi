"""The box on the plan follows today's size, and a pot follows the plant."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.catalog.models import Plant
from apps.spaces.miniplan import mini_plan_svg
from apps.spaces.models import Placement, Space
from saphi_rules import Obstacle
from saphi_rules import Space as RSpace
from saphi_rules.sun import sun_hours_at

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user("ana@example.com", onboarding="done")


@pytest.fixture
def pl(user):
    space = Space.objects.create(user=user, name="P", kind="garden", width_cm=400, length_cm=400)
    return Placement.objects.create(
        space=space,
        plant=Plant.objects.filter(kind="garden").first(),
        x_cm=200,
        y_cm=200,
        spread_x_cm=100,
        spread_y_cm=20,
    )


def _patch(client, pl, body):
    url = reverse("api-placement", args=[pl.space_id, pl.pk])
    return client.patch(url, json.dumps(body), content_type="application/json")


class TestPotShape:
    def test_follows_the_proportions_until_the_owner_picks(self, pl):
        assert pl.pot_round is False
        pl.spread_y_cm = 95
        assert pl.pot_round is True
        pl.pot_shape = "rect"
        assert pl.pot_round is False

    def test_the_api_saves_it_and_rejects_others(self, client, user, pl):
        client.force_login(user)
        res = _patch(client, pl, {"pot": 40, "pot_shape": "round"})
        assert res.json()["placement"]["pot_shape"] == "round"
        assert _patch(client, pl, {"pot_shape": "star"}).status_code == 400
        pl.refresh_from_db()
        assert pl.pot_shape == "round"

    def test_a_long_plant_gets_a_long_pot_and_no_circle(self, pl):
        pl.pot_diameter_cm = 90
        svg = mini_plan_svg(pl.space, [pl])
        assert '<g transform="translate(200 200)"><rect x="-4' in svg and "var(--pot)" in svg


def test_a_thumbnail_box_shrinks_with_the_plant(pl):
    assert 'width="100" height="20"' in mini_plan_svg(pl.space, [pl])
    pl.stage = "brote"
    small = mini_plan_svg(pl.space, [pl])
    assert 'width="35" height="7"' in small and 'width="100" height="20"' not in small


def test_the_ground_under_a_tree_loses_most_of_its_sun():
    tree = Obstacle(
        id="t", kind="tree", x_cm=200, y_cm=200, width_cm=400, length_cm=400, height_cm=600
    )
    h = sun_hours_at(RSpace(width_cm=800, length_cm=800, obstacles=(tree,)), 400, 400)
    assert h.effective <= 6


def test_the_plan_knows_the_zones_to_ask_for(client, user, pl):
    client.force_login(user)
    html = client.get(reverse("sandbox", args=[pl.space_id])).content.decode()
    assert '"zones"' in html and reverse("weather-set-zone") in html
