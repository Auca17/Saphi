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

    def test_progress_reflects_real_activity(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "romero", x=200)
        html = logged_client.get("/perfil/").content.decode()
        # the bar carries the level; the "puntos para" line keeps the goal
        assert "puntos para" in html


class TestHeaderLayout:
    """Distill: a name (or 'Tu perfil'), the level as a subtitle with the
    bar — no stat tiles, no point counts."""

    def test_header_shows_name_or_default_and_level_subtitle(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert "Tu perfil" in html
        assert "Nivel 1" in html and "Plantín" in html
        assert html.find("Nivel 1") < html.find("</header>")

    def test_no_stat_blocks(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'class="stat"' not in html
        assert "stat-blocks" not in html


class TestCollection:
    def test_every_catalog_species_rendered(self, logged_client, user):
        from apps.catalog.models import Plant

        html = logged_client.get("/perfil/").content.decode()
        total = Plant.objects.count()
        assert f"0/{total}" in html
        # all silhouettes stay in the markup, behind the expander
        assert html.count("Por descubrir") == total

    def test_silhouettes_all_behind_the_expander(self, logged_client, user):
        """Distill: the open grid shows only the user's own plants; every
        undiscovered silhouette waits behind 'Ver las N por descubrir'."""
        from apps.catalog.models import Plant

        mk_plant(mk_space(user), "lavanda")
        html = logged_client.get("/perfil/").content.decode()
        before, _, rest = html.partition('<details class="coll-more">')
        assert before.count("Por descubrir") == 0
        hidden = Plant.objects.count() - 1
        assert f"las {hidden} por descubrir" in rest
        assert rest.count("Por descubrir") == hidden

    def test_no_expander_without_undiscovered(self, logged_client, user):
        from apps.catalog.models import Plant

        space = mk_space(user, w=900, length=900)
        for i, plant in enumerate(Plant.objects.all()):
            mk_plant(space, None, plant=plant, x=20 + (i % 6) * 140, y=20 + (i // 6) * 140)
        html = logged_client.get("/perfil/").content.decode()
        assert '<details class="coll-more">' not in html
        assert "Por descubrir" not in html

    def test_placed_species_show_name_and_art_only(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "lavanda", x=200)
        html = logged_client.get("/perfil/").content.decode()
        assert "Lavanda" in html
        # distilled away: scientific name, rarity pill, 'desde el …'
        assert "Lavandula angustifolia" not in html
        assert "desde el" not in html

    def test_undiscovered_show_their_name(self, logged_client, user):
        mk_plant(mk_space(user), "lavanda")
        html = logged_client.get("/perfil/").content.decode()
        # nobody should have to guess a plant from its drawing
        hidden = html.partition('<details class="coll-more">')[2]
        assert "<h3>Tomate</h3>" in hidden and "Por descubrir" in hidden
        # distilled away: family name and '3×10 pts'
        assert "×10" not in html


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

    def test_deleting_the_account_sits_apart_at_the_end(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert html.index('id="coll-h"') < html.index('id="set-h"') < html.index("Cerrar sesión")
        assert html.index("Cerrar sesión") < html.index('class="danger-zone"')
        assert html.count('href="/perfil/borrar/"') == 1


class TestEarnedCard:
    def test_profile_loads_it_apart(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'hx-get="/perfil/logros/?resumen=1"' in html

    def test_lists_only_what_was_earned(self, logged_client, user):
        html = logged_client.get("/perfil/logros/?resumen=1").content.decode()
        assert "Todavía ninguno" in html and "<html" not in html
        space = mk_space(user)
        for i, slug in enumerate(("lavanda", "romero", "tomate", "lechuga", "albahaca")):
            mk_plant(space, slug, x=50 + 60 * i)
        html = logged_client.get("/perfil/logros/?resumen=1").content.decode()
        assert "Coleccionista" in html and "Bronce" in html
        assert "Cosechador" not in html

    def test_looking_at_the_card_does_not_spend_the_celebration(self, logged_client, user):
        from apps.gamification.models import AchievementUnlock

        logged_client.get("/perfil/logros/?resumen=1")
        assert not AchievementUnlock.objects.exists()
