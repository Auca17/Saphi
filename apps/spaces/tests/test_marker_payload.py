"""Sandbox page weight (S6): drawings ship only for the plants on the plan.

The embedded state used to carry the side and top-down drawings of every
species the space can hold (~212 KB raw of a ~277 KB page). Plants already
placed keep their drawings inline so the plan paints at once; the rest
come from one long-cached URL the client fetches after load.
"""

import json
import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from apps.catalog.models import Plant
from apps.spaces.example import seed_example
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return get_user_model().objects.create_user(email="m@example.com", onboarding="done")


@pytest.fixture
def auth(user):
    c = Client()
    c.force_login(user)
    return c


def _state(html: str) -> dict:
    m = re.search(r'id="saphi-state"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(m.group(1))


def test_page_inlines_drawings_only_for_placed_species(auth, user):
    space = seed_example(user, Space.Kind.HARVEST)
    state = _state(auth.get(f"/espacios/{space.pk}/").content.decode())
    placed = {p["pid"] for p in state["plants"]}
    assert placed
    for entry in state["catalog"]:
        if entry["slug"] in placed:
            assert entry["marker"] and entry["marker_top"], entry["slug"]
        else:
            assert "marker" not in entry and "marker_top" not in entry, entry["slug"]
    # every species still lists in the add-plant sheet
    assert {e["slug"] for e in state["catalog"]} == set(
        Plant.objects.filter(kind="harvest").values_list("slug", flat=True)
    )


def test_page_state_is_much_lighter(auth, user):
    space = seed_example(user, Space.Kind.HARVEST)
    html = auth.get(f"/espacios/{space.pk}/").content.decode()
    raw = re.search(r'id="saphi-state"[^>]*>(.*?)</script>', html, re.S).group(1)
    assert len(raw.encode()) < 90_000  # was ~258 KB with every drawing


def test_markers_url_serves_every_species_with_long_cache(auth, user):
    space = seed_example(user, Space.Kind.HARVEST)
    state = _state(auth.get(f"/espacios/{space.pk}/").content.decode())
    url = state["markers_url"]
    res = Client().get(url)  # plain catalog art: no session needed
    assert res.status_code == 200
    assert res["Content-Type"].startswith("application/json")
    assert "immutable" in res["Cache-Control"] and "max-age=31536000" in res["Cache-Control"]
    data = res.json()
    assert set(data) == {e["slug"] for e in state["catalog"]}
    for slug, mk in data.items():
        assert "<g" in mk["marker"] and "<svg" not in mk["marker"], slug
        assert mk["marker_top"]["base"], slug
    # the inline drawings are the same bytes the URL serves
    for entry in state["catalog"]:
        if "marker" in entry:
            assert data[entry["slug"]]["marker"] == entry["marker"]
            assert data[entry["slug"]]["marker_top"] == entry["marker_top"]


def test_stale_markers_version_is_not_cached_for_long():
    res = Client().get("/api/marcadores/harvest/?v=old")
    assert res.status_code == 200
    assert "immutable" not in res["Cache-Control"]
    assert res.json()


def test_unknown_kind_is_404():
    assert Client().get("/api/marcadores/zoo/").status_code == 404
