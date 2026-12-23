"""The preview cards and the "Tus plantas" counts on Inicio."""

import pytest

from apps.catalog.models import Plant
from apps.spaces.miniplan import MIN_ART, mini_plan_svg
from apps.spaces.models import Placement, Space
from apps.spaces.overview import garden_overview

pytestmark = pytest.mark.django_db


@pytest.fixture
def space(django_user_model):
    user = django_user_model.objects.create_user(email="o@example.com", password="x")
    return Space.objects.create(user=user, name="Cantero", width_cm=120, length_cm=200)


def _put(space, water, stage, x=60):
    plant = Plant.objects.filter(water=water).first()
    return Placement.objects.create(space=space, plant=plant, x_cm=x, y_cm=60, stage=stage)


def test_counts_stages_and_watering_in_order(space):
    waters = list(Plant.objects.order_by("water").values_list("water", flat=True))
    assert waters[0] < 4 and waters[-1] >= 7
    _put(space, waters[0], "brote")
    _put(space, waters[-1], "flor")
    _put(space, waters[-1], "flor")
    o = garden_overview([space])
    assert o["total"] == 3
    assert [(p["step"], p["n"]) for p in o["stages"]] == [
        ("brote", 1),
        ("crecimiento", 0),
        ("flor", 2),
        ("fruto", 0),
    ]
    assert [(p["step"], p["n"]) for p in o["water"]] == [("low", 1), ("mid", 0), ("high", 2)]


def test_nothing_to_count_without_plants(space, client):
    assert garden_overview([space]) is None
    client.force_login(space.user)
    assert "Tus plantas" not in client.get("/inicio/").content.decode()


def test_inicio_shows_the_counts(space, client):
    _put(space, Plant.objects.first().water, "brote")
    client.force_login(space.user)
    html = client.get("/inicio/").content.decode()
    assert "Tus plantas" in html and "1 en total" in html
    # an empty step takes no room in the bar nor in its key
    assert html.count('class="s-brote"') == 2 and "s-flor" not in html


def test_a_narrow_plot_has_no_stray_line_down_its_side(space):
    svg = mini_plan_svg(space, [])
    assert "M100 0V200" not in svg
    # dots, the same distance from both sides
    assert "M12 " in svg and "M108 " in svg


def test_a_tiny_plant_is_still_drawn_big_enough_to_see(space):
    pl = _put(space, Plant.objects.first().water, "")
    pl.spread_x_cm = pl.spread_y_cm = 5
    side = f"{200 * MIN_ART:g}"
    assert f'width="{side}" height="{side}"/>' in mini_plan_svg(space, [pl])
