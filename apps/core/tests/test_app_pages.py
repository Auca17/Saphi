"""App shell: /inicio/ placeholder and the four-tab bottom navigation."""

import pytest

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, django_user_model):
    client.force_login(
        django_user_model.objects.create_user("vecina@example.com", onboarding="done")
    )
    return client


class TestRequiresLogin:
    @pytest.mark.parametrize("path", ["/inicio/", "/jardin/", "/cosecha/", "/perfil/"])
    def test_anonymous_is_sent_to_entrar_with_next(self, client, path):
        response = client.get(path)
        assert response.status_code == 302
        assert response["Location"] == f"/entrar/?next={path}"


class TestInicio:
    def test_renders_the_home_sections(self, logged_client):
        response = logged_client.get("/inicio/")
        html = response.content.decode()
        assert response.status_code == 200
        for section in ("Hoy", "Clima"):
            assert "<h2" in html and section in html

    def test_bottom_nav_has_the_four_tabs(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        assert 'class="nav glass"' in html
        assert 'href="/inicio/"' in html
        assert 'href="/jardin/"' in html
        assert 'href="/cosecha/"' in html
        assert 'href="/perfil/"' in html
        for label in ("Inicio", "Jardín", "Cosecha", "Perfil"):
            assert label in html

    def test_nav_marks_the_current_tab(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        assert 'href="/inicio/" aria-current="page"' in html
        assert 'href="/jardin/" aria-current="page"' not in html


class TestPlaceholders:
    def test_perfil_is_the_real_page(self, logged_client):
        """M5 replaced the placeholder with the gamification profile."""
        html = logged_client.get("/perfil/").content.decode()
        assert "Muy pronto" not in html
        assert 'href="/perfil/" aria-current="page"' in html

    @pytest.mark.parametrize(
        ("path", "title"),
        [("/jardin/", "Jardín"), ("/cosecha/", "Cosecha")],
    )
    def test_space_tabs_render_the_space_list(self, logged_client, path, title):
        """M3 part C replaced the placeholders with the spaces list."""
        html = logged_client.get(path).content.decode()
        assert f"<h1>{title}</h1>" in html
        # distill: the space-creation form hides behind '+ Otro espacio'
        assert "Otro espacio" in html
        assert "Nuevo espacio" not in html
        assert f'href="{path}" aria-current="page"' in html


class TestPerfil:
    def test_perfil_shows_email_and_logout_form(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert "vecina@example.com" in html
        assert 'action="/salir/"' in html
        assert 'method="post"' in html
        assert "csrfmiddlewaretoken" in html
        assert "Cerrar sesión" in html
