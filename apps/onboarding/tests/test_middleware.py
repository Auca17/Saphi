"""O1/O5: OnboardingMiddleware — the guide hijacks app GETs, nothing else."""

import pytest

from apps.spaces.models import Space

pytestmark = pytest.mark.django_db


@pytest.fixture
def pending(client, django_user_model):
    """Logged-in, onboarding pending, no spaces — the guide must show."""
    user = django_user_model.objects.create_user("nueva@example.com")
    client.force_login(user)
    return client


class TestRedirectRule:
    def test_app_pages_redirect_to_the_guide(self, pending):
        response = pending.get("/inicio/")
        assert response.status_code == 302
        assert response["Location"] == "/guia/"

    def test_htmx_gets_hx_redirect_not_a_302(self, pending):
        response = pending.get("/inicio/", HTTP_HX_REQUEST="true")
        assert response.status_code == 200
        assert response["HX-Redirect"] == "/guia/"

    def test_post_requests_pass_through(self, pending):
        # A POST to a public endpoint is never turned into a guide redirect.
        response = pending.post("/clima/zona/", {"zone": "capital"})
        assert response.status_code == 302
        assert response["Location"] != "/guia/"

    def test_public_and_meta_paths_are_exempt(self, pending):
        for path in (
            "/",
            "/healthz",
            "/privacidad/",
            "/catalogo/",
            "/manifest.webmanifest",
            "/favicon.ico",
        ):
            response = pending.get(path)
            assert response.status_code != 302 or response["Location"] != "/guia/"

    def test_done_users_and_users_with_spaces_are_free(self, pending, django_user_model):
        user = django_user_model.objects.get(email="nueva@example.com")
        user.onboarding = "done"
        user.save(update_fields=["onboarding"])
        assert pending.get("/inicio/").status_code == 200
        user.onboarding = "pending"
        user.save(update_fields=["onboarding"])
        Space.objects.create(user=user, name="Patio", width_cm=300, length_cm=400)
        assert pending.get("/inicio/").status_code == 200


class TestAccountControlsAreReachable:
    """Privacy rights never depend on finishing the tutorial."""

    def test_delete_account_and_export_are_not_hijacked(self, pending):
        for path in ("/perfil/borrar/", "/perfil/datos.json"):
            response = pending.get(path)
            assert response.status_code == 200, path

    def test_goodbye_page_is_exempt(self, pending):
        assert pending.get("/cuenta-borrada/").status_code == 200
