"""The plot's real shape: zones through the API, the L asked when a space is
created, and the drawings that show it."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.catalog.models import Plant
from apps.share.models import ShareLink
from apps.spaces.api import ZONE_LIMIT
from apps.spaces.miniplan import mini_plan_svg
from apps.spaces.models import GroundZone, Placement, Space

pytestmark = pytest.mark.django_db

POOL = {"kind": "pool", "x": 100, "y": 100, "w": 200, "l": 150, "round": True}


@pytest.fixture
def user():
    return get_user_model().objects.create_user("ana@example.com", onboarding="done")


@pytest.fixture
def space(user):
    return Space.objects.create(user=user, name="Patio", width_cm=400, length_cm=600)


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client


def send(client, method, name, args, data=None):
    return getattr(client, method)(
        reverse(name, args=args), json.dumps(data or {}), content_type="application/json"
    )


def cut(space, **kw):
    box = {"x_cm": 200, "y_cm": 0, "width_cm": 200, "length_cm": 300, **kw}
    return space.zones.create(kind="out", **box)


class TestCrud:
    def test_create_edit_delete(self, auth, space):
        res = send(auth, "post", "api-zone-create", [space.pk], POOL)
        assert res.status_code == 201
        z = GroundZone.objects.get()
        assert z.round and (z.x_cm, z.width_cm, z.length_cm) == (100, 200, 150)
        res = send(auth, "patch", "api-zone", [space.pk, z.pk], {"x": 0, "round": False})
        z.refresh_from_db()
        assert res.status_code == 200 and (z.x_cm, z.y_cm, z.round) == (0, 100, False)
        assert send(auth, "delete", "api-zone", [space.pk, z.pk]).status_code == 200
        assert not GroundZone.objects.exists()

    @pytest.mark.parametrize(
        "over", [{"kind": "lava"}, {"x": 300}, {"y": 500}, {"w": 5}, {"l": "x"}, {"x": -10}]
    )
    def test_rejects_what_does_not_fit(self, auth, space, over):
        res = send(auth, "post", "api-zone-create", [space.pk], {**POOL, **over})
        assert res.status_code == 400 and res.json()["fields"]
        assert not GroundZone.objects.exists()

    def test_a_cut_is_never_round(self, auth, space):
        send(auth, "post", "api-zone-create", [space.pk], {**POOL, "kind": "out"})
        assert GroundZone.objects.get().round is False

    def test_limit(self, auth, space):
        for _ in range(ZONE_LIMIT):
            cut(space)
        assert send(auth, "post", "api-zone-create", [space.pk], POOL).status_code == 400

    def test_other_users_get_404(self, client, space):
        z = cut(space)
        client.force_login(get_user_model().objects.create_user("beto@example.com"))
        assert send(client, "post", "api-zone-create", [space.pk], POOL).status_code == 404
        assert send(client, "patch", "api-zone", [space.pk, z.pk], {"x": 0}).status_code == 404
        assert send(client, "delete", "api-zone", [space.pk, z.pk]).status_code == 404
        assert GroundZone.objects.filter(pk=z.pk, x_cm=200).exists()

    def test_a_plant_on_the_pool_is_flagged(self, auth, space):
        Placement.objects.create(
            space=space, plant=Plant.objects.get(slug="lavanda"), x_cm=200, y_cm=175
        )
        res = send(auth, "post", "api-zone-create", [space.pk], POOL)
        assert "no_soil" in [i["kind"] for i in res.json()["issues"]]


class TestResize:
    @pytest.mark.parametrize("w,x,width", [(600, 400, 200), (300, 100, 200), (150, 0, 150)])
    def test_the_cut_follows_its_edge(self, auth, space, w, x, width):
        z = cut(space)
        res = send(auth, "patch", "api-space-edit", [space.pk], {"w": w})
        z.refresh_from_db()
        assert res.status_code == 200
        assert (z.x_cm, z.y_cm, z.width_cm, z.length_cm) == (x, 0, width, 300)
        assert res.json()["zones"][0]["x"] == x

    def test_a_pool_only_moves_when_it_would_fall_outside(self, auth, space):
        z = space.zones.create(kind="pool", x_cm=200, y_cm=0, width_cm=200, length_cm=100)
        send(auth, "patch", "api-space-edit", [space.pk], {"w": 600})
        z.refresh_from_db()
        assert z.x_cm == 200
        send(auth, "patch", "api-space-edit", [space.pk], {"w": 300})
        z.refresh_from_db()
        assert z.x_cm == 100


class TestLShape:
    def form(self, **kw):
        return {"kind": "garden", "name": "Patio", "w_m": "4", "l_m": "6", **kw}

    @pytest.mark.parametrize(
        "corner,x,y", [("tl", 0, 0), ("tr", 200, 0), ("bl", 0, 300), ("br", 200, 300)]
    )
    def test_created_with_the_missing_corner(self, auth, corner, x, y):
        auth.post(reverse("space-create"), self.form(shape="l", corner=corner))
        z = GroundZone.objects.get()
        assert (z.kind, z.x_cm, z.y_cm, z.width_cm, z.length_cm) == ("out", x, y, 200, 300)
        assert z.space.area_m2 == 18

    @pytest.mark.parametrize(
        "extra", [{}, {"shape": "rect", "corner": "tl"}, {"shape": "l", "corner": "zz"}]
    )
    def test_otherwise_a_rectangle(self, auth, extra):
        auth.post(reverse("space-create"), self.form(**extra))
        assert Space.objects.get().area_m2 == 24
        assert not GroundZone.objects.exists()


class TestDrawings:
    def test_thumbnail_shows_the_l_and_the_pool(self, space):
        plain = mini_plan_svg(space, [])
        assert "--water" not in plain and "Q400 600" in plain and "--bed-major" in plain
        cut(space)
        space.zones.create(kind="pool", x_cm=0, y_cm=400, width_cm=200, length_cm=150)
        drawn = mini_plan_svg(Space.objects.get(pk=space.pk), [])
        assert "var(--water)" in drawn
        # the corner cut off is gone, the two it leaves are there
        assert "Q400 0 " not in drawn and "Q200 0 " in drawn and "Q200 300 " in drawn

    def test_a_pool_inside_the_cut_is_not_drawn(self, space):
        cut(space)
        space.zones.create(kind="pool", x_cm=210, y_cm=10, width_cm=150, length_cm=150)
        assert "--water" not in mini_plan_svg(space, [])

    @pytest.mark.parametrize("fmt", ["svg", "png"])
    def test_postal_has_no_unresolved_colors(self, client, space, fmt):
        for i, kind in enumerate(GroundZone.Kind.values):
            space.zones.create(kind=kind, x_cm=0, y_cm=i * 100, width_cm=200, length_cm=90)
        res = client.get(reverse(f"share-postal-{fmt}", args=[ShareLink.issue(space).token]))
        assert res.status_code == 200
        assert fmt == "png" or b"var(--" not in res.content

    def test_the_shared_page_draws_it(self, client, space):
        space.zones.create(
            **{"kind": "pool", "x_cm": 0, "y_cm": 0, "width_cm": 100, "length_cm": 100}
        )
        html = client.get(ShareLink.issue(space).get_absolute_url()).content.decode()
        assert "var(--water)" in html
