"""R1: Spanish singular/plural agreement on the profile and logros pages.

"Faltan 1 especies" is wrong twice — the verb and the noun. Every counter
the user sees must use the singular form at 1 and the plural otherwise.
"""

import pytest

from apps.gamification import services
from apps.weather.models import PrecautionDone

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, user):
    client.force_login(user)
    return client


def logros_html(client):
    return client.get("/perfil/logros/").content.decode()


class TestHeaderStats:
    def test_singular_forms(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        html = logged_client.get("/perfil/").content.decode()
        assert "1</b> <span>especie</span>" in html
        assert "1</b> <span>semana</span>" in html
        assert "especies</span>" not in html
        assert "semanas</span>" not in html

    def test_plural_forms(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "romero", x=300)
        html = logged_client.get("/perfil/").content.decode()
        assert "2</b> <span>especies</span>" in html
        assert "puntos</span>" in html

    def test_zero_is_plural(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert "0</b> <span>especies</span>" in html
        assert "0</b> <span>semanas</span>" in html


class TestLevelSentence:
    def test_falta_un_punto(self, logged_client, user):
        """points_to_next == 1 → 'falta 1 punto para X'."""
        # 1 space (10) + 3 placements (6) + 3 species (45)
        # + 10 precautions (50) + 28 days (28) = 139 → falta 1 para Cultivador
        space = mk_space(user, days_ago=27)
        mk_plant(space, "lavanda")
        mk_plant(space, "romero", x=300)
        mk_plant(space, "hortensia", x=200, y=400)
        for i in range(10):
            PrecautionDone.objects.create(user=user, key=f"granizo-2026-01-{i + 1:02d}")
        html = logged_client.get("/perfil/").content.decode()
        assert "falta 1 punto para Cultivador" in html
        assert "faltan 1" not in html

    def test_faltan_puntos(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert "faltan 60 puntos para Brote" in html


class TestLogrosRemaining:
    """Each chain renders 'Falta 1 <singular>' and 'Faltan N <plural>'."""

    def test_coleccionista(self, logged_client, user):
        space = mk_space(user, w=900, length=900)
        for i, slug in enumerate(("lavanda", "romero", "hortensia", "agapanto")):
            mk_plant(space, slug, x=50 + i * 60, y=100)
        html = logros_html(logged_client)
        assert "Falta 1 especie plantada" in html
        assert "Faltan 1" not in html

    def test_coleccionista_plural(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_plant(space, "romero", x=300)
        html = logros_html(logged_client)
        assert "Faltan 3 especies plantadas" in html

    def test_constancia(self, logged_client, monkeypatch):
        monkeypatch.setattr(services, "activity_streak_weeks", lambda u, today=None: 3)
        html = logros_html(logged_client)
        assert "Falta 1 semana seguida" in html

    def test_constancia_plural(self, logged_client, monkeypatch):
        monkeypatch.setattr(services, "activity_streak_weeks", lambda u, today=None: 2)
        html = logros_html(logged_client)
        assert "Faltan 2 semanas seguidas" in html

    def test_buenos_vecinos_singular(self, logged_client):
        html = logros_html(logged_client)
        assert "Falta 1 espacio sin problemas" in html

    def test_buenos_vecinos_plural(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda", x=100, y=100)
        mk_plant(space, "romero", x=300, y=100)
        mk_plant(space, "flechilla", x=200, y=400)
        html = logros_html(logged_client)
        assert "Faltan 2 espacios sin problemas" in html

    def test_polinizadores(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda", x=100, y=100)
        mk_plant(space, "agapanto", x=300, y=100)
        html = logros_html(logged_client)
        assert "Falta 1 especie polinizadora en un espacio" in html

    def test_polinizadores_plural(self, logged_client, user):
        space = mk_space(user)
        mk_plant(space, "lavanda", x=100, y=100)
        html = logros_html(logged_client)
        assert "Faltan 2 especies polinizadoras en un espacio" in html

    def test_previsor_clima_singular(self, logged_client):
        html = logros_html(logged_client)
        assert "Falta 1 precaución de clima tomada" in html

    def test_previsor_clima_plural(self, logged_client, user):
        for i in range(8):
            PrecautionDone.objects.create(user=user, key=f"granizo-2026-01-{i + 1:02d}")
        html = logros_html(logged_client)
        assert "Faltan 2 precauciones de clima tomadas" in html


class TestLogrosComplete:
    def test_completed_chain_uses_plural_unit(self, logged_client, user):
        for i in range(25):
            PrecautionDone.objects.create(user=user, key=f"granizo-2026-01-{i + 1:02d}")
        html = logros_html(logged_client)
        assert "Completo · 25 precauciones de clima tomadas" in html
