"""O1/O2/O5: the three guided steps, skip, and the auto-show rules."""

import pytest
from django.utils import timezone

from apps.onboarding.models import FunnelEvent
from apps.spaces.models import Space
from apps.waitlist.models import Nursery, Signup, Zone

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("nueva@example.com")


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


def _steps(client, plants=None):
    """Drive the three steps; returns the final POST response."""
    client.post("/guia/", {"zone": "capital"})
    client.post("/guia/espacio/", {"type": "patio", "preset": "0"})
    plants = plants if plants is not None else ["lavanda", "menta", "salvia-mexicana"]
    return client.post("/guia/plantas/", {"plants": plants})


class TestStep1Zone:
    def test_get_renders_and_records_started_once(self, logged, user):
        logged.get("/guia/")
        logged.get("/guia/")
        assert FunnelEvent.objects.filter(user=user, step="onboarding_started").count() == 1

    def test_post_saves_zone_and_moves_on(self, logged, user):
        response = logged.post("/guia/", {"zone": "maipu"})
        user.refresh_from_db()
        assert user.zone == "maipu"
        assert response["Location"] == "/guia/espacio/"
        assert FunnelEvent.objects.filter(user=user, step="step_1_done").exists()

    def test_bad_zone_shows_error(self, logged):
        response = logged.post("/guia/", {"zone": "mordor"})
        assert response.status_code == 200

    def test_waitlist_signup_prefills_and_greets(self, logged, user):
        nursery = Nursery.objects.create(name="Vivero Andino", slug="andino", zone="maipu")
        Signup.objects.create(
            name="Nueva",
            email="NUEVA@example.com",
            zone=Zone.MAIPU,
            space_type=Signup.SpaceType.BALCON,
            nursery=nursery,
            source="qr",
            consent_at=timezone.now(),
        )
        response = logged.get("/guia/")
        body = response.content.decode()
        assert "¡Qué bueno verte! Te anotaste desde Vivero Andino" in body
        assert 'value="maipu" selected' in body
        # The signup row is not modified.
        assert Signup.objects.get(email__iexact="nueva@example.com").nursery_id == nursery.pk

    def test_signup_without_nursery_shows_no_greeting(self, logged, user):
        Signup.objects.create(
            name="Nueva",
            email="nueva@example.com",
            zone=Zone.CAPITAL,
            space_type=Signup.SpaceType.PATIO,
            source="link",
            consent_at=timezone.now(),
        )
        response = logged.get("/guia/")
        assert "Te anotaste desde" not in response.content.decode()
        assert 'value="capital" selected' in response.content.decode()


class TestStep2Space:
    def test_post_stores_session_and_moves_on(self, logged):
        response = logged.post("/guia/espacio/", {"type": "balcon", "preset": "0"})
        assert response["Location"] == "/guia/plantas/"
        session = logged.session["onb_space"]
        assert session == {"type": "balcon", "w": 100, "l": 300}

    def test_custom_dims_override(self, logged):
        response = logged.post(
            "/guia/espacio/", {"type": "patio", "preset": "custom", "w_m": "2,5", "l_m": "4"}
        )
        assert logged.session["onb_space"] == {"type": "patio", "w": 250, "l": 400}
        assert response["Location"] == "/guia/plantas/"

    def test_bad_type_is_rejected(self, logged):
        response = logged.post("/guia/espacio/", {"type": "duplex", "preset": "0"})
        assert response.status_code == 200
        assert "onb_space" not in logged.session

    def test_signup_space_type_is_prefilled(self, logged, user):
        Signup.objects.create(
            name="Nueva",
            email="nueva@example.com",
            zone=Zone.CAPITAL,
            space_type=Signup.SpaceType.TERRAZA,
            source="link",
            consent_at=timezone.now(),
        )
        response = logged.get("/guia/espacio/")
        assert 'value="terraza" checked' in response.content.decode()


class TestStep3Plants:
    def test_native_reason_is_argentina_not_mendoza(self, logged, monkeypatch):
        from apps.catalog.models import Plant
        from apps.onboarding import views

        native = Plant.objects.filter(native=True).first()
        native.sowing_months = []
        native.save(update_fields=["sowing_months"])
        monkeypatch.setattr(
            views.services, "suggest_compatible_plants", lambda *args, **kwargs: [native]
        )
        logged.post("/guia/espacio/", {"type": "patio", "preset": "0"})
        body = logged.get("/guia/plantas/").content.decode()
        assert "Nativa de Argentina" in body
        assert "Nativa de Mendoza" not in body

    def test_get_shows_suggestions(self, logged):
        logged.post("/guia/espacio/", {"type": "patio", "preset": "0"})
        response = logged.get("/guia/plantas/")
        body = response.content.decode()
        assert 'name="plants"' in body

    def test_post_creates_space_plants_and_lands_on_sandbox(self, logged, user):
        response = _steps(logged)
        space = Space.objects.get(user=user)
        assert response["Location"] == f"/espacios/{space.pk}/"
        assert space.placements.count() == 3
        user.refresh_from_db()
        assert user.onboarding == "done"
        assert user.coach_mark is True
        for step in ("step_2_done", "step_3_done", "completed", "first_space_created"):
            assert FunnelEvent.objects.filter(user=user, step=step).exists()

    def test_post_requires_between_one_and_three(self, logged, user):
        logged.post("/guia/espacio/", {"type": "patio", "preset": "0"})
        response = logged.post("/guia/plantas/", {"plants": []})
        assert response.status_code == 200
        assert not Space.objects.filter(user=user).exists()
        response = logged.post(
            "/guia/plantas/",
            {"plants": ["lavanda", "menta", "salvia-mexicana", "agapanto"]},
        )
        assert response.status_code == 200
        assert not Space.objects.filter(user=user).exists()

    def test_huerta_creates_a_harvest_space(self, logged, user):
        logged.post("/guia/", {"zone": "capital"})
        logged.post("/guia/espacio/", {"type": "huerta", "preset": "0"})
        response = logged.post("/guia/plantas/", {"plants": ["tomate", "lechuga", "albahaca"]})
        space = Space.objects.get(user=user)
        assert space.kind == "harvest"
        assert response["Location"] == f"/espacios/{space.pk}/"


class TestSkip:
    def test_skip_marks_and_never_comes_back(self, logged, user):
        response = logged.post("/guia/saltar/")
        assert response["Location"] == "/inicio/"
        user.refresh_from_db()
        assert user.onboarding == "skipped"
        assert FunnelEvent.objects.filter(user=user, step="skipped").exists()
        # And the guide never reappears on the app pages.
        assert logged.get("/inicio/").status_code == 200

    def test_skip_get_is_not_allowed(self, logged):
        assert logged.get("/guia/saltar/").status_code == 405


class TestNeverShownTwice:
    def test_done_user_is_not_redirected(self, logged, user):
        _steps(logged)
        assert logged.get("/inicio/").status_code == 200
        assert logged.get("/jardin/").status_code == 200

    def test_pending_user_with_spaces_is_not_redirected(self, logged, user):
        Space.objects.create(user=user, name="Patio", width_cm=300, length_cm=400)
        assert logged.get("/inicio/").status_code == 200

    def test_pending_without_spaces_is_guided(self, logged):
        response = logged.get("/inicio/")
        assert response.status_code == 302
        assert response["Location"] == "/guia/"

    def test_public_and_guide_pages_are_exempt(self, logged):
        for path in ("/guia/", "/guia/espacio/", "/catalogo/", "/privacidad/"):
            assert logged.get(path).status_code == 200

    def test_api_and_post_requests_are_not_hijacked(self, logged, user):
        space = Space.objects.create(user=user, name="Patio", width_cm=300, length_cm=400)
        # spaces exist, so no redirect anyway — check POST too.
        assert logged.post("/clima/zona/", {"zone": "capital"}).status_code == 302
        space.delete()
        user.refresh_from_db()
        response = logged.get("/api/espacios/1/", HTTP_ACCEPT="application/json")
        assert response.status_code in (301, 404)  # never 302 to /guia/

    def test_anonymous_gets_login_not_guide(self, client):
        response = client.get("/inicio/")
        assert response["Location"].startswith("/entrar/")


class TestCoachDismiss:
    def test_post_clears_the_flag(self, logged, user):
        user.coach_mark = True
        user.save(update_fields=["coach_mark"])
        response = logged.post("/guia/vista/")
        assert response.status_code == 200
        user.refresh_from_db()
        assert user.coach_mark is False

    def test_anonymous_cannot_dismiss(self, client):
        assert client.post("/guia/vista/").status_code == 302


class TestV4Guidance:
    """demo-v4 (S3, S9): the space step explains soil pH, and a suggestion
    that needs care says so instead of promising an easy plant."""

    def test_space_step_explains_how_to_check_ph(self, logged):
        body = logged.get("/guia/espacio/").content.decode()
        assert "¿Cómo sé el pH de mi suelo?" in body
        assert "7,5 a 8,3" in body

    def test_suggestion_with_conditions_says_so(self, logged, monkeypatch):
        from apps.catalog.models import Plant
        from apps.onboarding import views

        frutilla = Plant.objects.get(slug="frutilla")
        monkeypatch.setattr(
            views.services, "suggest_compatible_plants", lambda *args, **kwargs: [frutilla]
        )
        logged.post("/guia/espacio/", {"type": "huerta", "preset": "0"})
        body = logged.get("/guia/plantas/").content.decode()
        assert "Posible con condiciones: mirá la ficha" in body
        assert 'href="/catalogo/frutilla/"' in body


class TestPlanTour:
    """The hands-on tour of the plan: once after the guide, or on request."""

    def _space(self, user):
        return Space.objects.create(user=user, name="Patio", width_cm=300, length_cm=400)

    def test_shows_only_when_due_or_asked(self, logged, user):
        url = f"/espacios/{self._space(user).pk}/"
        assert "js/tour" not in logged.get(url).content.decode()
        assert "js/tour" in logged.get(url + "?tutorial=1").content.decode()
        user.coach_mark = True
        user.save(update_fields=["coach_mark"])
        body = logged.get(url).content.decode()
        assert "js/tour" in body
        assert "Saltar" in body  # never a trap

    def test_replay_opens_the_first_space(self, logged, user):
        first = self._space(user)
        self._space(user)
        response = logged.get("/guia/tutorial/")
        assert response["Location"] == f"/espacios/{first.pk}/?tutorial=1"

    def test_replay_without_a_space_goes_to_the_guide(self, logged):
        assert logged.get("/guia/tutorial/")["Location"] == "/guia/"

    def test_replay_never_opens_someone_elses_space(self, logged, django_user_model):
        self._space(django_user_model.objects.create_user(email="otra@example.com"))
        assert logged.get("/guia/tutorial/")["Location"] == "/guia/"

    def test_perfil_links_the_replay(self, logged, user):
        self._space(user)
        assert 'href="/guia/tutorial/"' in logged.get("/perfil/").content.decode()
