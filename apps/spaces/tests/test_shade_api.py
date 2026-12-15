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


# A medianera along the north edge, sticking out of the bed on both sides.
WALL = {"kind": "wall", "x": -100, "y": 0, "w": 600, "l": 20, "h": 250}
CLOTH = {"kind": "cloth", "x": 0, "y": 0, "w": 200, "l": 200, "from": 7, "to": 20, "pct": 50}


def _kinds(res):
    return [i["kind"] for i in res.json()["issues"]]


@pytest.fixture
def winter(space):
    space.season = "winter"
    space.save()
    return space


class TestCreate:
    def test_wall_is_persisted_with_its_height(self, auth, space):
        res = post_json(auth, shades_url(space), WALL)
        assert res.status_code == 201
        sh = ShadeObject.objects.get()
        assert sh.space == space
        assert (sh.kind, sh.x_cm, sh.y_cm, sh.width_cm, sh.length_cm) == ("wall", -100, 0, 600, 20)
        assert (sh.height_cm, sh.from_hour, sh.to_hour, sh.blocks_pct) == (250, 0, 24, 100)
        assert res.json()["shade"] == {
            "id": sh.pk,
            "kind": "wall",
            "x": -100,
            "y": 0,
            "w": 600,
            "l": 20,
            "h": 250,
            "from": 0,
            "to": 24,
            "pct": 100,
        }

    def test_solid_hours_are_ignored_the_sun_decides(self, auth, space):
        res = post_json(auth, shades_url(space), {**WALL, "from": 7, "to": 9, "pct": 35})
        assert res.status_code == 201
        sh = ShadeObject.objects.get()
        assert (sh.from_hour, sh.to_hour, sh.blocks_pct) == (0, 24, 100)

    def test_height_defaults_by_kind(self, auth, space):
        tree = {"kind": "tree", "x": 250, "y": -150, "w": 300, "l": 300}
        assert post_json(auth, shades_url(space), tree).status_code == 201
        assert ShadeObject.objects.get().height_cm == 600

    def test_north_wall_in_winter_warns_with_the_hours(self, auth, winter, lavender):
        # lavender 80 cm south of a 2.5 m medianera: shaded all winter day
        res = post_json(auth, shades_url(winter), WALL)
        issue = next(i for i in res.json()["issues"] if i["kind"] == "low_sun")
        assert issue["a"] == issue["b"] == lavender.pk
        assert issue["type"] == "Poco sol"
        assert issue["text"].startswith("La lavanda necesita 6 h de sol y acá le llegan unas 0.")
        assert "La pared le hace sombra de 9 a 19 h." in issue["text"]
        hours = res.json()["sun_hours"][str(lavender.pk)]
        assert (
            hours["effective"] == 0
            and hours["min"] == 6
            and hours["by"] == [res.json()["shade"]["id"]] * 10
        )
        assert hours["start"] == 9 and hours["end"] == 19

    def test_the_same_wall_in_summer_is_fine(self, auth, space, lavender):
        res = post_json(auth, shades_url(space), WALL)
        assert "low_sun" not in _kinds(res)

    def test_cloth_keeps_its_percentage_and_hours(self, auth, space):
        res = post_json(auth, shades_url(space), CLOTH)
        assert res.status_code == 201
        sh = ShadeObject.objects.get()
        assert (sh.blocks_pct, sh.from_hour, sh.to_hour, sh.height_cm) == (50, 7, 20, None)

    @pytest.mark.parametrize(
        ("body", "field"),
        [
            ({**WALL, "kind": "toldo"}, "kind"),
            ({**WALL, "x": -700}, "x"),  # more than 5 m out of the bed
            ({**WALL, "w": 1500}, "w"),  # longer than the bed + both margins
            ({**WALL, "x": 300, "w": 700}, "x"),  # runs past the 5 m margin
            ({**WALL, "l": 5}, "l"),
            ({**WALL, "h": 10}, "h"),
            ({**WALL, "h": 4000}, "h"),
            ({**CLOTH, "x": 300}, "x"),  # cloth stays over the bed
            ({**CLOTH, "from": 16, "to": 16}, "to"),
            ({**CLOTH, "to": 25}, "to"),
            ({**CLOTH, "pct": 40}, "pct"),
            ({**WALL, "x": "a"}, "x"),
        ],
    )
    def test_validation(self, auth, space, body, field):
        res = post_json(auth, shades_url(space), body)
        assert res.status_code == 400
        assert field in res.json()["fields"]
        assert not ShadeObject.objects.exists()


def _wall(space, **kw):
    base = {
        "space": space,
        "kind": "wall",
        "x_cm": -100,
        "y_cm": 0,
        "width_cm": 600,
        "length_cm": 20,
        "height_cm": 250,
    }
    base.update(kw)
    return ShadeObject.objects.create(**base)


class TestEditDelete:
    def test_lower_wall_and_recompute(self, auth, winter, lavender):
        sh = _wall(winter)
        res = patch_json(auth, shade_url(winter, sh), {"h": 40})
        assert res.status_code == 200
        sh.refresh_from_db()
        assert sh.height_cm == 40
        assert res.json()["shade"]["h"] == 40
        # a 40 cm curb's winter noon shadow (~60 cm) no longer reaches the
        # lavender 80 cm away; mornings and evenings it still does
        assert res.json()["sun_hours"][str(lavender.pk)]["effective"] > 0

    def test_move_it_away(self, auth, winter, lavender):
        sh = _wall(winter)
        res = patch_json(auth, shade_url(winter, sh), {"y": 380})
        assert res.status_code == 200
        assert "low_sun" not in _kinds(res)  # now south of the lavender

    def test_patch_rejects_a_bad_height_and_keeps_the_row(self, auth, space):
        sh = _wall(space)
        res = patch_json(auth, shade_url(space, sh), {"h": 0})
        assert res.status_code == 400
        sh.refresh_from_db()
        assert sh.height_cm == 250

    def test_cloth_hours_still_edit(self, auth, space):
        sh = ShadeObject.objects.create(
            space=space,
            kind="cloth",
            x_cm=0,
            y_cm=0,
            width_cm=200,
            length_cm=200,
            from_hour=7,
            to_hour=16,
            blocks_pct=50,
        )
        assert patch_json(auth, shade_url(space, sh), {"from": 17}).status_code == 400
        assert patch_json(auth, shade_url(space, sh), {"to": 18}).status_code == 200
        sh.refresh_from_db()
        assert (sh.from_hour, sh.to_hour) == (7, 18)

    def test_delete(self, auth, winter, lavender):
        sh = _wall(winter)
        res = auth.delete(shade_url(winter, sh))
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
        sh = _wall(foreign, x_cm=0)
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
        assert h["effective"] == 7.5 and h["under_cloth"] == 13 and h["covered"] is True

    def test_space_without_shades_is_unchanged(self, auth, space, lavender):
        data = auth.get(reverse("api-space", args=[space.pk])).json()
        assert data["shades"] == [] and data["sun_hours"] == {}
        assert data["issues"] == []

    def test_sun_block_tells_sunrise_sunset_and_solar_noon(self, auth, space):
        sun = auth.get(reverse("api-space", args=[space.pk])).json()["sun"]
        # pinned summer in Mendoza: up ~6:30, down ~20:40, highest ~13:35
        assert 6.3 < sun["sunrise_h"] < 6.7 and 20.5 < sun["sunset_h"] < 20.8
        assert sun["solar_noon_h"] == pytest.approx(13.59)

    def test_deleting_the_space_deletes_its_shades(self, auth, space):
        _wall(space)
        space.delete()
        assert not ShadeObject.objects.exists()
