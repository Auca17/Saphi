"""Perfil page tests (M5): the real tab with level, collection, settings —
and NO achievement list (that stays behind the trophy icon)."""

import pytest

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, user):
    client.force_login(user)
    return client


class TestAccess:
    def test_anonymous_is_sent_to_entrar(self, client):
        response = client.get("/perfil/")
        assert response.status_code == 302
        assert response["Location"].startswith("/entrar/")

    def test_nav_marks_perfil_current(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'href="/perfil/" aria-current="page"' in html


class TestLevel:
    def test_new_user_is_plantin(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert "Plantín" in html
        assert "Nivel 1" in html
        assert 'role="progressbar"' in html

    def test_points_reflect_real_activity(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "romero", x=200)
        html = logged_client.get("/perfil/").content.decode()
        # 1 space (10) + 2 placements (4) + 2 species (30) + 1 day (1) = 45
        assert ">45</b>" in html
        assert "<span>puntos</span>" in html


class TestCollection:
    def test_every_catalog_species_rendered(self, logged_client, user):
        from apps.catalog.models import Plant

        html = logged_client.get("/perfil/").content.decode()
        total = Plant.objects.count()
        assert f"0/{total}" in html
        assert html.count("Sin descubrir") == total

    def test_placed_species_show_name_and_count(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "lavanda", x=200)
        html = logged_client.get("/perfil/").content.decode()
        assert "Lavanda" in html
        assert "Lavandula angustifolia" in html
        assert "×2" in html

    def test_undiscovered_show_family_and_points(self, logged_client, user):
        mk_plant(mk_space(user), "lavanda")
        html = logged_client.get("/perfil/").content.decode()
        assert "Sin descubrir" in html
        assert "pts" in html


class TestTrophyHidesAchievements:
    def test_trophy_icon_links_to_logros(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'href="/perfil/logros/"' in html
        assert "#i-trophy" in html

    def test_achievement_list_is_not_on_the_profile(self, logged_client, user):
        """Founder requirement: the full list renders ONLY behind the trophy."""
        html = logged_client.get("/perfil/").content.decode()
        for name in ("Coleccionista", "Constancia", "Cosechador", "Bronce"):
            assert name not in html


class TestSettings:
    def test_email_zone_and_logout(self, logged_client, user):
        html = logged_client.get("/perfil/").content.decode()
        assert "jardinera@example.com" in html
        assert 'action="/clima/zona/"' in html
        assert 'name="zone"' in html
        assert 'action="/salir/"' in html
        assert 'method="post"' in html
        assert "Cerrar sesión" in html

    def test_zone_select_marks_current(self, logged_client, user):
        user.zone = "maipu"
        user.save(update_fields=["zone"])
        html = logged_client.get("/perfil/").content.decode()
        assert 'value="maipu" selected' in html

    def test_export_and_delete_links(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'href="/perfil/datos.json"' in html
        assert 'href="/perfil/borrar/"' in html
        assert "Descargar mis datos" in html
        assert "Borrar mi cuenta" in html
