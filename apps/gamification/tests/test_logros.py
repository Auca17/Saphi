"""Trophy achievements page tests (M5): /perfil/logros/ is the only place
the full list is rendered; unlocking a tier celebrates exactly once."""

import pytest

from apps.gamification.models import AchievementUnlock
from apps.weather.models import PrecautionDone

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, user):
    client.force_login(user)
    return client


class TestAccess:
    def test_anonymous_is_sent_to_entrar(self, client):
        response = client.get("/perfil/logros/")
        assert response.status_code == 302
        assert response["Location"].startswith("/entrar/")


class TestLogrosPage:
    def test_renders_every_chain(self, logged_client):
        html = logged_client.get("/perfil/logros/").content.decode()
        for name in (
            "Coleccionista",
            "Constancia",
            "Buenos vecinos",
            "Amigo de los polinizadores",
            "Previsor del clima",
        ):
            assert name in html

    def test_unearnable_chains_do_not_render(self, logged_client):
        """'Lector de sol' and 'Cosechador' have no data source yet and
        must not be listed (founder review, R2)."""
        html = logged_client.get("/perfil/logros/").content.decode()
        assert "Lector de sol" not in html
        assert "Cosechador" not in html

    def test_shows_real_progress(self, logged_client, user):
        space = mk_space(user)
        for i, slug in enumerate(("lavanda", "romero", "hortensia", "agapanto")):
            mk_plant(space, slug, x=50 + i * 80, y=100)
        html = logged_client.get("/perfil/logros/").content.decode()
        assert "4/5" in html  # coleccionista: 4 species toward bronce (5)

    def test_locked_chains_show_lock_medal(self, logged_client):
        html = logged_client.get("/perfil/logros/").content.decode()
        assert 'class="medal locked"' in html or "ach locked" in html

    def test_no_plus_copy(self, logged_client):
        """ADR 0001 is out of scope: no Plus, discounts or billing copy."""
        html = logged_client.get("/perfil/logros/").content.decode()
        for word in ("Saphi Plus", "descuento", "US$", "20%"):
            assert word not in html


class TestCelebration:
    def _reach_bronze(self, user):
        space = mk_space(user)
        for i, slug in enumerate(("lavanda", "romero", "hortensia", "agapanto", "menta")):
            mk_plant(space, slug, x=50 + i * 60, y=100)

    def test_unlock_records_rows_and_celebrates_once(self, logged_client, user):
        self._reach_bronze(user)
        html = logged_client.get("/perfil/logros/").content.decode()
        assert AchievementUnlock.objects.filter(user=user, chain="coleccionista", tier=1).exists()
        assert "Nuevo logro" in html
        assert "Coleccionista" in html and "Bronce" in html

        # second visit: recorded, so the celebration does not repeat
        html = logged_client.get("/perfil/logros/").content.decode()
        assert "Nuevo logro" not in html

    def test_new_tier_celebrates_again(self, logged_client, user):
        self._reach_bronze(user)
        logged_client.get("/perfil/logros/")
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-10")
        html = logged_client.get("/perfil/logros/").content.decode()
        assert "Nuevo logro" in html
        assert "Previsor del clima" in html

    def test_no_data_no_unlocks(self, logged_client, user):
        logged_client.get("/perfil/logros/")
        assert not AchievementUnlock.objects.filter(user=user).exists()
