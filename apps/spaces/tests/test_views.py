"""HTML views: tab lists, space creation, example seed, sandbox page."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.spaces.example import GARDEN_NAME, HARVEST_NAME, seed_example
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user("ana@example.com", onboarding="done")


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client


class TestTabs:
    def test_jardin_lists_only_garden_spaces(self, auth, user):
        Space.objects.create(user=user, name="Frente", width_cm=400, length_cm=600)
        Space.objects.create(user=user, name="Cantero", kind="harvest", width_cm=120, length_cm=300)
        res = auth.get(reverse("jardin"))
        body = res.content.decode()
        assert res.status_code == 200
        assert "Frente" in body and "Cantero" not in body

    def test_cosecha_lists_only_harvest_spaces(self, auth, user):
        Space.objects.create(user=user, name="Cantero", kind="harvest", width_cm=120, length_cm=300)
        res = auth.get(reverse("cosecha"))
        assert "Cantero" in res.content.decode()

    def test_empty_state_offers_the_example(self, auth):
        res = auth.get(reverse("jardin"))
        body = res.content.decode()
        assert GARDEN_NAME in body
        assert reverse("space-example", args=["garden"]) in body

    def test_tabs_require_login(self, client):
        assert client.get(reverse("jardin")).status_code == 302


class TestSpaceCreate:
    def test_create_space(self, auth, user):
        res = auth.post(
            reverse("space-create"),
            {"kind": "garden", "name": "Patio", "w_m": "3,5", "l_m": "6", "depth_cm": "40"},
        )
        space = Space.objects.get()
        assert res.status_code == 302
        assert res["Location"] == reverse("sandbox", args=[space.pk])
        assert (space.width_cm, space.length_cm, space.depth_cm) == (350, 600, 40)

    def test_create_validation(self, auth):
        for data in (
            {"kind": "garden", "name": "", "w_m": "3", "l_m": "3"},
            {"kind": "garden", "name": "x", "w_m": "0.1", "l_m": "3"},
            {"kind": "garden", "name": "x", "w_m": "abc", "l_m": "3"},
            {"kind": "nope", "name": "x", "w_m": "3", "l_m": "3"},
        ):
            assert auth.post(reverse("space-create"), data).status_code == 400
        assert not Space.objects.exists()

    def test_out_of_range_rerenders_the_form_inline(self, auth):
        """S1: 100 x 300 m must come back as the page with a friendly
        per-field message, never a raw text body."""
        res = auth.post(
            reverse("space-create"),
            {"kind": "garden", "name": "Campo", "w_m": "100", "l_m": "300", "depth_cm": "100"},
        )
        body = res.content.decode()
        assert res.status_code == 400
        assert res["Content-Type"].startswith("text/html")
        assert "invalid space" not in body
        assert '<details class="section disclose" open' in body
        # the bad field is flagged, described, focused, and keeps its value
        assert 'id="f-l" name="l_m"' in body
        assert 'aria-invalid="true"' in body
        assert 'aria-describedby="f-l-err"' in body
        assert 'value="300"' in body and 'value="Campo"' in body
        assert "Tiene que medir entre 0,3 y 100 m." in body
        assert body.count('aria-invalid="true"') == 1  # 100 m wide is allowed
        assert "autofocus" in body
        assert not Space.objects.exists()

    def test_bad_depth_is_reported_not_dropped(self, auth):
        res = auth.post(
            reverse("space-create"),
            {"kind": "garden", "name": "x", "w_m": "3", "l_m": "3", "depth_cm": "10000"},
        )
        body = res.content.decode()
        assert res.status_code == 400
        assert "La profundidad va de 1 a 300 cm." in body
        assert '<details class="field full disclose" open' in body
        assert not Space.objects.exists()

    def test_unparseable_size_names_the_format(self, auth):
        res = auth.post(
            reverse("space-create"), {"kind": "garden", "name": "x", "w_m": "abc", "l_m": "3"}
        )
        assert "Escribí un número, por ejemplo 3,5." in res.content.decode()

    def test_form_declares_the_client_side_ranges(self, auth):
        body = auth.get(reverse("jardin")).content.decode()
        assert "data-validate" in body
        assert 'data-min="0.3" data-max="100"' in body
        assert "Entre 0,3 y 100 m" in body


class TestExample:
    def test_seed_garden_example(self, auth, user):
        res = auth.post(reverse("space-example", args=["garden"]))
        space = Space.objects.get()
        assert res["Location"] == reverse("sandbox", args=[space.pk])
        assert space.name == GARDEN_NAME
        assert space.placements.count() == 10
        assert Placement.objects.filter(plant__slug="hortensia").exists()

    def test_seed_harvest_example(self, auth, user):
        auth.post(reverse("space-example", args=["harvest"]))
        space = Space.objects.get()
        assert space.name == HARVEST_NAME
        assert space.depth_cm == 40
        assert space.placements.count() == 8
        assert all(pl.planted_at for pl in space.placements.all())

    def test_example_is_idempotent(self, auth, user):
        auth.post(reverse("space-example", args=["garden"]))
        auth.post(reverse("space-example", args=["garden"]))
        assert Space.objects.count() == 1


class TestSandbox:
    def test_sandbox_renders_module_and_state(self, auth, user):
        space = seed_example(user, "garden")
        res = auth.get(reverse("sandbox", args=[space.pk]))
        body = res.content.decode()
        assert res.status_code == 200
        assert "js/sandbox.js" in body
        assert 'id="saphi-state"' in body
        assert 'type="application/json" nonce="' in body
        state = body.split('id="saphi-state"', 1)[1].split("</script>", 1)[0]
        assert "&quot;" not in state
        assert '"space"' in state
        assert 'name="csrf"' in body
        assert 'data-act="roots"' in body  # Ver raíces tool
        assert "hortensia" in body  # catalog embedded

    def test_sandbox_404_for_other_users(self, auth, other_user_factory=None):
        from django.contrib.auth import get_user_model as gum

        other = gum().objects.create_user("otro@example.com")
        foreign = Space.objects.create(user=other, name="Ajeno", width_cm=100, length_cm=100)
        assert auth.get(reverse("sandbox", args=[foreign.pk])).status_code == 404
