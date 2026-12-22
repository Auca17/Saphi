"""JSON API tests: auth, ownership, validation, engine parity."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

import saphi_rules as rules
from apps.catalog.glosslink import GlossLinker
from apps.catalog.rules_adapter import all_pair_specs
from apps.spaces.engine import issue_dict, to_rules_space
from apps.spaces.example import seed_example
from apps.spaces.models import Placement, Space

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
    return Space.objects.create(user=user, name="Frente", width_cm=400, length_cm=600, soil_ph=7.8)


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client


def api_url(space, suffix=""):
    return reverse("api-space", args=[space.pk]) + suffix


def placements_url(space):
    return reverse("api-placement-create", args=[space.pk])


def placement_url(space, pl):
    return reverse("api-placement", args=[space.pk, pl.pk])


def post_json(client, url, data):
    return client.post(url, json.dumps(data), content_type="application/json")


def patch_json(client, url, data):
    return client.patch(url, json.dumps(data), content_type="application/json")


class TestAuth:
    def test_anonymous_get_redirects_to_login(self, client, space):
        res = client.get(api_url(space))
        assert res.status_code == 302
        assert "entrar" in res["Location"] or "login" in res["Location"]

    def test_anonymous_post_redirects_or_forbidden(self, client, space):
        res = post_json(client, placements_url(space), {"pid": "lavanda"})
        assert res.status_code in (302, 403)

    def test_csrf_required(self, space, user):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(user)
        res = post_json(strict, placements_url(space), {"pid": "lavanda"})
        assert res.status_code == 403


class TestOwnership:
    def test_other_users_space_404(self, auth, other_user, user):
        foreign = Space.objects.create(user=other_user, name="De otro", width_cm=100, length_cm=100)
        assert auth.get(api_url(foreign)).status_code == 404
        assert post_json(auth, placements_url(foreign), {"pid": "lavanda"}).status_code == 404
        assert auth.delete(api_url(foreign, "editar/")).status_code == 404

    def test_other_users_placement_404(self, auth, user, other_user):
        foreign = Space.objects.create(user=other_user, name="De otro", width_cm=100, length_cm=100)
        pl = Placement.objects.create(space=foreign, plant=_plant("lavanda"), x_cm=50, y_cm=50)
        own = Space.objects.create(user=user, name="Mío", width_cm=100, length_cm=100)
        assert patch_json(auth, placement_url(own, pl), {"x": 30}).status_code == 404
        assert auth.delete(placement_url(own, pl)).status_code == 404
        assert auth.get(reverse("api-placement-sheet", args=[own.pk, pl.pk])).status_code == 404


def _plant(slug):
    from apps.catalog.models import Plant

    return Plant.objects.get(slug=slug)


class TestSpaceState:
    def test_state_shape(self, auth, space):
        pl = Placement.objects.create(space=space, plant=_plant("lavanda"), x_cm=50, y_cm=50)
        data = auth.get(api_url(space)).json()
        assert data["space"]["w"] == 400 and data["space"]["l"] == 600
        assert data["plants"][0]["uid"] == pl.pk
        assert data["plants"][0]["pid"] == "lavanda"
        assert {"issues", "stats", "catalog", "sun"} <= set(data)
        assert all(p["kind"] == "garden" for p in data["catalog"])
        lavanda = next(c for c in data["catalog"] if c["slug"] == "lavanda")  # placed: inline art
        assert "<g" in lavanda["marker"]  # inner SVG, no wrapper
        assert "<svg" not in lavanda["marker"]

    def test_seeded_example_issues_match_engine(self, auth, user):
        space = seed_example(user, "garden")
        data = auth.get(api_url(space)).json()
        # One shared linker, as the server builds it: each term links once.
        linker = GlossLinker()
        expected = [
            issue_dict(i, linker)
            for i in rules.compute_issues(to_rules_space(space), all_pair_specs())
        ]
        assert data["issues"] == expected
        assert len(data["issues"]) > 0  # the example is designed to show issues
        assert data["stats"]["problem_count"] == sum(1 for i in expected if i["sev"] != "good")


class TestPlacementCreate:
    def test_create_with_explicit_position(self, auth, space):
        res = post_json(auth, placements_url(space), {"pid": "lavanda", "x": 100, "y": 120})
        assert res.status_code == 201
        pl = Placement.objects.get()
        assert (pl.x_cm, pl.y_cm) == (100, 120)
        assert res.json()["placement"]["uid"] == pl.pk
        assert "issues" in res.json() and "stats" in res.json()

    def test_create_without_position_finds_free_spot(self, auth, space):
        res = post_json(auth, placements_url(space), {"pid": "romero"})
        assert res.status_code == 201
        pl = Placement.objects.get()
        assert 0 <= pl.x_cm <= 400 and 0 <= pl.y_cm <= 600

    def test_create_footprint_inside_bounds(self, auth, space):
        # Lavanda spreads 60 cm; x=10 would hang outside the space.
        res = post_json(auth, placements_url(space), {"pid": "lavanda", "x": 10, "y": 100})
        assert res.status_code == 400
        assert "x" in res.json()["fields"]

    def test_create_unknown_or_wrong_kind_plant(self, auth, space):
        assert post_json(auth, placements_url(space), {"pid": "tomate"}).status_code == 400
        assert post_json(auth, placements_url(space), {"pid": "nada"}).status_code == 400

    def test_create_rejects_bad_types_and_json(self, auth, space):
        res = post_json(auth, placements_url(space), {"pid": "lavanda", "x": "cerca"})
        assert res.status_code == 400
        res = auth.post(placements_url(space), "no-json", content_type="application/json")
        assert res.status_code == 400

    def test_create_potted(self, auth, space):
        res = post_json(
            auth, placements_url(space), {"pid": "menta", "x": 100, "y": 100, "pot": 30}
        )
        assert res.status_code == 201
        assert Placement.objects.get().pot_diameter_cm == 30


class TestPlacementPatchDelete:
    @pytest.fixture
    def pl(self, space):
        return Placement.objects.create(space=space, plant=_plant("lavanda"), x_cm=100, y_cm=100)

    def test_move(self, auth, space, pl):
        res = patch_json(auth, placement_url(space, pl), {"x": 200, "y": 200})
        assert res.status_code == 200
        pl.refresh_from_db()
        assert (pl.x_cm, pl.y_cm) == (200, 200)

    def test_move_out_of_bounds_rejected(self, auth, space, pl):
        res = patch_json(auth, placement_url(space, pl), {"x": 395})
        assert res.status_code == 400

    def test_resize_and_pot(self, auth, space, pl):
        res = patch_json(auth, placement_url(space, pl), {"sx": 30, "sy": 30, "pot": 40})
        assert res.status_code == 200
        pl.refresh_from_db()
        assert (pl.spread_x_cm, pl.pot_diameter_cm) == (30, 40)
        res = patch_json(auth, placement_url(space, pl), {"pot": None})
        pl.refresh_from_db()
        assert pl.pot_diameter_cm is None

    def test_planted_at(self, auth, space, pl):
        res = patch_json(auth, placement_url(space, pl), {"planted_at": "2024-10-01"})
        assert res.status_code == 200
        assert pl.__class__.objects.get(pk=pl.pk).planted_at.isoformat() == "2024-10-01"
        res = patch_json(auth, placement_url(space, pl), {"planted_at": "ayer"})
        assert res.status_code == 400

    def test_delete(self, auth, space, pl):
        res = auth.delete(placement_url(space, pl))
        assert res.status_code == 200
        assert not Placement.objects.exists()
        assert "issues" in res.json()


class TestSpacePatchDelete:
    def test_patch_fields(self, auth, space):
        res = patch_json(
            auth,
            api_url(space, "editar/"),
            {"name": "Patio", "irrigation": "goteo", "season": "summer", "depth": 30},
        )
        assert res.status_code == 200
        space.refresh_from_db()
        assert (space.name, space.irrigation, space.season, space.depth_cm) == (
            "Patio",
            "goteo",
            "summer",
            30,
        )

    def test_patch_invalid(self, auth, space):
        res = patch_json(auth, api_url(space, "editar/"), {"irrigation": "aspersion"})
        assert res.status_code == 400
        res = patch_json(auth, api_url(space, "editar/"), {"w": 10})
        assert res.status_code == 400
        res = patch_json(auth, api_url(space, "editar/"), {"name": "x" * 100})
        assert res.status_code == 400

    def test_patch_size_errors_are_friendly_per_field(self, auth, space):
        """S1: the Detalles size form shows these under each input."""
        res = patch_json(auth, api_url(space, "editar/"), {"w": 10000, "l": 30000, "depth": 1000})
        assert res.status_code == 400
        fields = res.json()["fields"]
        assert set(fields) == {"l", "depth"}
        assert fields["l"] == "Tiene que medir entre 0,3 y 100 m."
        assert fields["depth"] == "La profundidad va de 1 a 300 cm."
        space.refresh_from_db()
        assert space.width_cm == 400  # nothing saved on a partial error

    def test_patch_dimensions_rechecks_issues(self, auth, space):
        Placement.objects.create(space=space, plant=_plant("lavanda"), x_cm=350, y_cm=550)
        before = auth.get(api_url(space)).json()["issues"]
        res = patch_json(auth, api_url(space, "editar/"), {"w": 500})
        assert res.status_code == 200
        assert res.json()["issues"] != before or res.json()["space"]["w"] == 500

    def test_delete_space(self, auth, space):
        res = auth.delete(api_url(space, "editar/"))
        assert res.status_code == 200
        assert not Space.objects.exists()


class TestSheetAndRoots:
    def test_sheet_payload(self, auth, space):
        pl = Placement.objects.create(space=space, plant=_plant("lavanda"), x_cm=100, y_cm=100)
        res = auth.get(reverse("api-placement-sheet", args=[space.pk, pl.pk]))
        data = res.json()
        assert data["stage"] in ("brote", "crecimiento", "flor", "fruto")
        assert [s["key"] for s in data["stages"]] == ["brote", "crecimiento", "flor", "fruto"]
        assert all("<svg" in s["art"] for s in data["stages"])
        assert data["plant"]["slug"] == "lavanda"

    def test_roots_payload(self, auth, space):
        pl = Placement.objects.create(space=space, plant=_plant("romero"), x_cm=100, y_cm=100)
        res = auth.get(reverse("api-space-roots", args=[space.pk]))
        item = res.json()["items"][0]
        assert item["uid"] == pl.pk
        assert item["root_depth_cm"] == pl.plant.root_depth_cm_max
        assert item["root_type"] == pl.plant.get_root_type_display()
        assert item["color"] == pl.plant.color
        # roots are tinted with the species color so they match the sandbox marker
        assert pl.plant.color in item["frag"]["svg"]
        assert {"svg", "cx", "soil_y", "depth_px", "spread_px"} <= set(item["frag"])


class TestUndoSnapshot:
    """Undo PATCHes the full placement snapshot; plants without a count send
    `count: null`. That hit int(None) -> 500 while the toast said the change
    was undone (BUG-undo-count-null, caught by the E2E suite)."""

    def test_patch_with_null_count_restores_position(self, auth, space):
        pl = Placement.objects.create(space=space, plant=_plant("lavanda"), x_cm=50, y_cm=50)
        res = patch_json(
            auth, placement_url(space, pl), {"x": 120, "y": 80, "count": None, "pot": None}
        )
        assert res.status_code == 200, res.content
        pl.refresh_from_db()
        assert (pl.x_cm, pl.y_cm, pl.count) == (120, 80, None)
