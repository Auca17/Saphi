"""The plant sheet tells its reader where they already have the plant."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.art.templatetags.art_tags import soil_cut
from apps.catalog.models import Plant
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db


def place(user, slug="lavanda", stage="", count=None):
    space = Space.objects.create(user=user, name="Patio de Ana", width_cm=400, length_cm=400)
    return Placement.objects.create(
        space=space,
        plant=Plant.objects.get(slug=slug),
        x_cm=100,
        y_cm=100,
        stage=stage,
        count=count,
    )


@pytest.fixture
def ana():
    return get_user_model().objects.create_user("ana@example.com", onboarding="done")


def sheet(client, slug="lavanda"):
    return client.get(reverse("plant-detail", args=[slug]))


def test_own_spaces_and_stage(client, ana):
    place(ana, stage="flor", count=3)
    client.force_login(ana)
    res = sheet(client)
    assert res.context["mine"][0]["n"] == 3
    assert [s["key"] for s in res.context["steps"] if s["here"]] == ["flor"]
    assert "Patio de Ana (3)" in res.content.decode()


def test_nobody_else_sees_them(client, ana):
    place(ana)
    assert "Patio de Ana" not in sheet(client).content.decode()
    client.force_login(get_user_model().objects.create_user("beto@example.com", onboarding="done"))
    res = sheet(client)
    assert res.context["mine"] == [] and "Patio de Ana" not in res.content.decode()


def test_soil_cut_shows_the_depth_and_escapes_it():
    svg = soil_cut("daucus-carota", "30 <b> cm")
    assert "30 &lt;b&gt; cm" in svg and svg.startswith("<svg")
    assert soil_cut("no-such-species") == ""
