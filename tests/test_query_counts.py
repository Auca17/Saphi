"""Regression pins: maximum SQL queries per page (docs/performance.md).

Every number here was measured by scripts/measure_queries.py after the
P1 pass — a failing test means a query came back (usually a lazy FK in a
loop). Raise a cap only with a documented reason in docs/performance.md.
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.spaces.example import seed_example
from apps.spaces.models import Placement, Space
from apps.waitlist.models import Nursery, Zone
from apps.weather.models import Forecast

pytestmark = pytest.mark.django_db

User = get_user_model()

# Keep in sync with the "after" column in docs/performance.md. The caps are
# one or two above the measured value so cosmetic changes (a session write,
# a CSRF save) do not flake the suite — real N+1 regressions always blow
# far past the cap.
MAX_QUERIES = {
    "landing": 5,
    "landing-qr": 6,
    "catalog": 4,
    "plant-detail": 6,
    "glossary": 4,
    "inicio": 12,  # +1: care tasks (harvest PR) read the user's placements once
    "inicio-two-spaces": 22,  # S6: was 27; care pass shares rows, shades, glossary, pairs
    "jardin": 8,  # +1: placements__plant prefetch for the card plan previews, +1: ground zones
    "sandbox": 12,
    "api-space": 12,
    "api-roots": 6,
    "perfil": 13,
    "logros": 30,
    "sandbox-big": 14,
    "api-space-big": 14,
    "api-patch-big": 13,  # +1: ground zones
}


@pytest.fixture
def user():
    return User.objects.create_user("ana@example.com", zone=Zone.CAPITAL, onboarding="done")


@pytest.fixture
def garden(user):
    """The 10-plant example garden."""
    return seed_example(user, Space.Kind.GARDEN)


@pytest.fixture
def forecast():
    """One 5-day forecast so Inicio renders the weather strip."""
    today = timezone.localdate()
    for off in range(5):
        Forecast.objects.create(
            zone=Zone.CAPITAL,
            date=today + timedelta(days=off),
            temperature_max_c=24.0,
            temperature_min_c=13.0,
            precipitation_mm=0.0,
            wind_gusts_kmh=20.0,
            humidity_min_pct=40.0,
            weather_code=1,
        )


@pytest.fixture
def big_space(user):
    """A space with 200 placements — the scale ceiling the sandbox must hold."""
    space = Space.objects.create(
        user=user, kind=Space.Kind.HARVEST, name="Big", width_cm=1200, length_cm=1200
    )
    from apps.catalog.models import Plant

    plants = list(Plant.objects.filter(kind="harvest")[:7])
    for i in range(200):
        Placement.objects.create(
            space=space,
            plant=plants[i % len(plants)],
            x_cm=40 + (i % 20) * 55,
            y_cm=40 + (i // 20) * 55,
        )
    return space


def assert_max_queries(django_assert_max_num_queries, client, method, path, cap, body=None):
    with django_assert_max_num_queries(cap):
        if method == "GET":
            response = client.get(path)
        else:
            response = client.patch(path, data=body or {}, content_type="application/json")
    assert response.status_code == 200, f"{path} -> {response.status_code}"


class TestPublicPages:
    def test_landing(self, client, django_assert_max_num_queries):
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/", MAX_QUERIES["landing"]
        )

    def test_landing_qr(self, client, django_assert_max_num_queries):
        Nursery.objects.create(name="Vivero Demo", slug="vivero-demo", zone=Zone.CAPITAL)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            "/v/vivero-demo/",
            MAX_QUERIES["landing-qr"],
        )

    def test_catalog(self, client, django_assert_max_num_queries):
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/catalogo/", MAX_QUERIES["catalog"]
        )

    def test_plant_detail(self, client, django_assert_max_num_queries):
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            "/catalogo/tomate/",
            MAX_QUERIES["plant-detail"],
        )

    def test_glossary(self, client, django_assert_max_num_queries):
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/glosario/", MAX_QUERIES["glossary"]
        )


class TestAppPages:
    def test_inicio(self, client, user, forecast, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/inicio/", MAX_QUERIES["inicio"]
        )

    def test_inicio_with_spaces(self, client, user, forecast, django_assert_max_num_queries):
        # The fixture-free test above never runs the per-space care pass;
        # a real user has both example spaces (the seeded demo measured 35-47).
        seed_example(user, Space.Kind.GARDEN)
        seed_example(user, Space.Kind.HARVEST)
        client.force_login(user)
        client.get("/inicio/")  # first visit writes the issue sightings
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            "/inicio/",
            MAX_QUERIES["inicio-two-spaces"],
        )

    def test_jardin(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/jardin/", MAX_QUERIES["jardin"]
        )

    def test_sandbox(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            f"/espacios/{garden.pk}/",
            MAX_QUERIES["sandbox"],
        )

    def test_api_space(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            f"/api/espacios/{garden.pk}/",
            MAX_QUERIES["api-space"],
        )

    def test_api_roots(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            f"/api/espacios/{garden.pk}/raices/",
            MAX_QUERIES["api-roots"],
        )

    def test_perfil(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/perfil/", MAX_QUERIES["perfil"]
        )

    def test_logros(self, client, user, garden, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries, client, "GET", "/perfil/logros/", MAX_QUERIES["logros"]
        )


class TestAtScale:
    """The 200-placement space: counts must stay flat, not grow with N."""

    def test_sandbox_big(self, client, user, big_space, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            f"/espacios/{big_space.pk}/",
            MAX_QUERIES["sandbox-big"],
        )

    def test_api_space_big(self, client, user, big_space, django_assert_max_num_queries):
        client.force_login(user)
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "GET",
            f"/api/espacios/{big_space.pk}/",
            MAX_QUERIES["api-space-big"],
        )

    def test_api_patch_big(self, client, user, big_space, django_assert_max_num_queries):
        client.force_login(user)
        pl = big_space.placements.order_by("id").first()
        assert_max_queries(
            django_assert_max_num_queries,
            client,
            "PATCH",
            f"/api/espacios/{big_space.pk}/plantas/{pl.pk}/",
            MAX_QUERIES["api-patch-big"],
            body={"notes": "pin"},
        )
