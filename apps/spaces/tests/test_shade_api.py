"""Hand-drawn shade objects through the JSON API (demo-v4 S7): create,
edit, delete, validation, ownership, and the sun findings they drive."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.catalog.models import Plant
from apps.spaces.models import Placement, ShadeObject, Space

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user("ana@example.com")


@pytest.fixture
def other_user():
    return User.objects.create_user("betito@example.com")


@pytest.fixture
def space(user):
    # pinned summer: daylight 7 h to 20 h, whatever today's date is
    return Space.objects.create(
        user=user, name="Patio", width_cm=400, length_cm=400, season="summer"
    )


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def lavender(space):
    # full sun: needs 6 h
    return Placement.objects.create(
        space=space, plant=Plant.objects.get(slug="lavanda"), x_cm=100, y_cm=100
    )


def shades_url(space):
    return reverse("api-shade-create", args=[space.pk])


def shade_url(space, sh):
    return reverse("api-shade", args=[space.pk, sh.pk])


def post_json(client, url, data):
    return client.post(url, json.dumps(data), content_type="application/json")


def patch_json(client, url, data):
    return client.patch(url, json.dumps(data), content_type="application/json")


WALL = {"kind": "wall", "x": 0, "y": 0, "w": 200, "l": 200, "from": 7, "to": 16}


def _kinds(res):
    return [i["kind"] for i in res.json()["issues"]]


class TestCreate:
    def test_wall_is_persisted_and_returned(self, auth, space):
        res = post_json(auth, shades_url(space), WALL)
        assert res.status_code == 201
        sh = ShadeObject.objects.get()
        assert sh.space == space
        assert (sh.kind, sh.x_cm, sh.y_cm, sh.width_cm, sh.length_cm) == ("wall", 0, 0, 200, 200)
        assert (sh.from_hour, sh.to_hour, sh.blocks_pct) == (7, 16, 100)
        assert res.json()["shade"] == {
            "id": sh.pk,
            "kind": "wall",
            "x": 0,
            "y": 0,
            "w": 200,
            "l": 200,
            "from": 7,
            "to": 16,
            "pct": 100,
        }

    def test_wall_over_a_sun_plant_warns(self, auth, space, lavender):
        res = post_json(auth, shades_url(space), WALL)
        issue = next(i for i in res.json()["issues"] if i["kind"] == "low_sun")
        assert issue["a"] == issue["b"] == lavender.pk
        assert issue["type"] == "Poco sol"
        assert issue["text"].startswith("La lavanda necesita 6 h de sol y acá le llegan unas 4.")
        assert res.json()["stats"]["problem_count"] == 1
        hours = res.json()["sun_hours"][str(lavender.pk)]
        assert hours["effective"] == 4 and hours["min"] == 6 and hours["direct"] == 4
        assert hours["start"] == 7 and hours["end"] == 20 and len(hours["light"]) == 13

    def test_cloth_keeps_its_percentage(self, auth, space):
        res = post_json(auth, shades_url(space), {**WALL, "kind": "cloth", "pct": 50})
        assert res.status_code == 201
        assert ShadeObject.objects.get().blocks_pct == 50

    def test_non_cloth_always_blocks_everything(self, auth, space):
        res = post_json(auth, shades_url(space), {**WALL, "pct": 35})
        assert res.status_code == 201
        assert ShadeObject.objects.get().blocks_pct == 100

    @pytest.mark.parametrize(
        ("patch", "field"),
        [
            ({"kind": "toldo"}, "kind"),
            ({"x": 300}, "x"),  # 300 + 200 > 400 cm wide
            ({"l": 5}, "l"),
            ({"from": 16, "to": 16}, "to"),
            ({"to": 25}, "to"),
            ({"kind": "cloth", "pct": 40}, "pct"),
            ({"x": "a"}, "x"),
        ],
    )
    def test_validation(self, auth, space, patch, field):
        res = post_json(auth, shades_url(space), {**WALL, **patch})
        assert res.status_code == 400
        assert field in res.json()["fields"]
        assert not ShadeObject.objects.exists()


class TestEditDelete:
    def test_patch_moves_and_recomputes(self, auth, space, lavender):
        sh = ShadeObject.objects.create(
            space=space,
            kind="wall",
            x_cm=0,
            y_cm=0,
            width_cm=200,
            length_cm=200,
            from_hour=7,
            to_hour=16,
        )
        res = patch_json(auth, shade_url(space, sh), {"x": 200, "to": 18})
        assert res.status_code == 200
        sh.refresh_from_db()
        assert (sh.x_cm, sh.to_hour) == (200, 18)
        assert "low_sun" not in _kinds(res)  # the lavender is in the sun again
        assert res.json()["shade"]["x"] == 200

    def test_patch_rejects_a_bad_range_and_keeps_the_row(self, auth, space):
        sh = ShadeObject.objects.create(
            space=space,
            kind="wall",
            x_cm=0,
            y_cm=0,
            width_cm=200,
            length_cm=200,
            from_hour=7,
            to_hour=16,
        )
        res = patch_json(auth, shade_url(space, sh), {"from": 17})
        assert res.status_code == 400
        sh.refresh_from_db()
        assert sh.from_hour == 7

    def test_delete(self, auth, space, lavender):
        sh = ShadeObject.objects.create(
            space=space,
            kind="roof",
            x_cm=0,
            y_cm=0,
            width_cm=200,
            length_cm=200,
            from_hour=7,
            to_hour=20,
        )
        res = auth.delete(shade_url(space, sh))
        assert res.status_code == 200
        assert not ShadeObject.objects.exists()
        assert "low_sun" not in _kinds(res)
        assert res.json()["sun_hours"] == {}


class TestOwnership:
    def test_cannot_draw_in_someone_elses_space(self, auth, other_user):
        foreign = Space.objects.create(user=other_user, name="Ajeno", width_cm=400, length_cm=400)
        assert post_json(auth, shades_url(foreign), WALL).status_code == 404
        assert not ShadeObject.objects.exists()

    def test_cannot_edit_or_delete_someone_elses_shade(self, auth, user, other_user):
        foreign = Space.objects.create(user=other_user, name="Ajeno", width_cm=400, length_cm=400)
        sh = ShadeObject.objects.create(
            space=foreign,
            kind="wall",
            x_cm=0,
            y_cm=0,
            width_cm=100,
            length_cm=100,
            from_hour=7,
            to_hour=12,
        )
        own = Space.objects.create(user=user, name="Mío", width_cm=400, length_cm=400)
        for sp in (foreign, own):  # direct, and smuggled through my own space
            assert patch_json(auth, shade_url(sp, sh), {"x": 50}).status_code == 404
            assert auth.delete(shade_url(sp, sh)).status_code == 404
        sh.refresh_from_db()
        assert sh.x_cm == 0

    def test_anonymous_cannot_draw(self, client, space):
        res = post_json(client, shades_url(space), WALL)
        assert res.status_code in (302, 403)
        assert not ShadeObject.objects.exists()


class TestState:
    def test_state_carries_shades_and_sun_hours(self, auth, space, lavender):
        ShadeObject.objects.create(
            space=space,
            kind="cloth",
            x_cm=0,
            y_cm=0,
            width_cm=200,
            length_cm=200,
            from_hour=7,
            to_hour=20,
            blocks_pct=50,
        )
        data = auth.get(reverse("api-space", args=[space.pk])).json()
        assert [s["kind"] for s in data["shades"]] == ["cloth"]
        h = data["sun_hours"][str(lavender.pk)]
        assert h["effective"] == 6.5 and h["under_cloth"] == 13 and h["covered"] is True

    def test_space_without_shades_is_unchanged(self, auth, space, lavender):
        data = auth.get(reverse("api-space", args=[space.pk])).json()
        assert data["shades"] == [] and data["sun_hours"] == {}
        assert data["issues"] == []

    def test_deleting_the_space_deletes_its_shades(self, auth, space):
        ShadeObject.objects.create(
            space=space,
            kind="wall",
            x_cm=0,
            y_cm=0,
            width_cm=100,
            length_cm=100,
            from_hour=7,
            to_hour=12,
        )
        space.delete()
        assert not ShadeObject.objects.exists()
