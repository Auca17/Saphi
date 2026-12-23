"""demo-v4 copy on the public catalog (S1, S2, S3, S8, S9): what a beginner
reads on a plant sheet and a catalog card — sun hours, toxicity, roots that
hold back neighbours or lift floors, "posible con condiciones" and how to
check the soil pH."""

import pytest

pytestmark = pytest.mark.django_db


def sheet(client, slug):
    response = client.get(f"/catalogo/{slug}/")
    assert response.status_code == 200
    return response.content.decode()


class TestSunHours:
    def test_full_sun_crop_says_its_hours(self, client):
        html = sheet(client, "tomate")
        assert "Al menos 6 h de sol directo; ideal 8 h." in html

    def test_part_sun_plant_says_it_and_afternoon_shade(self, client):
        html = sheet(client, "lechuga")
        assert "Al menos 3 h de sol directo; ideal 6 h." in html
        assert "En verano agradece sombra de tarde." in html
        assert "sombra de tarde" not in sheet(client, "tomate")


class TestStrawberry:
    def test_possible_with_conditions_and_the_steps(self, client):
        html = sheet(client, "frutilla")
        assert "¿Se puede en Mendoza?" in html
        assert "Posible con condiciones" in html
        assert "maceta o cantero elevado" in html
        assert "de 4 a 6 h" in html
        assert "media sombra del 35 al 50 %" in html
        assert "goteo" in html and "mulch" in html
        assert "entre febrero y mayo" in html
        assert "sensible a la sal" in html

    def test_plants_without_conditions_have_no_block(self, client):
        assert "¿Se puede en Mendoza?" not in sheet(client, "lavanda")


class TestToxicity:
    def test_chinaberry_warns_for_kids_and_pets(self, client):
        html = sheet(client, "paraiso")
        assert "Tóxica para chicos y mascotas" in html
        assert "Los frutos (bolitas amarillas) son tóxicos" in html

    def test_tomato_leaves_get_a_note_not_a_label(self, client):
        # demo-v5 S8: plants we eat name the toxic part without the label
        html = sheet(client, "tomate")
        assert "Tóxica" not in html
        assert "Qué parte es tóxica" in html
        assert "Las hojas y los tallos (no el fruto maduro)" in html

    def test_catalog_card_shows_the_warning(self, client):
        html = client.get("/catalogo/", {"q": "paraíso"}).content.decode()
        # one word on the card, so every card stays the same height; the
        # sheet says for whom
        assert '<span class="pill crit">Tóxica</span>' in html
        html = client.get("/catalogo/", {"q": "lavanda"}).content.decode()
        assert "Tóxica" not in html


class TestRoots:
    def test_walnut_names_the_plants_it_holds_back(self, client):
        html = sheet(client, "nogal")
        assert "Sus raíces sueltan una sustancia que frena el crecimiento de plantas" in html
        for name in ("tomate", "papa", "frutilla"):
            assert name in html
        assert "a más de 9,5 m del tronco o en maceta" in html

    def test_walnut_hurts_growth_not_the_food(self, client):
        """demo-v5 (S4): juglone means less yield, not poisoned food."""
        html = sheet(client, "nogal")
        assert "no las vuelve tóxicas para comer" in html
        assert "no uses hojas de nogal como" in html

    def test_sensitive_plant_says_to_keep_away_from_a_walnut(self, client):
        html = sheet(client, "tomate")
        assert "Cerca de un nogal crece mal" in html

    def test_invasive_roots_keep_away_from_walls(self, client):
        html = sheet(client, "morera")
        assert "Plantala a más de 4 m de paredes y caños." in html
        html = sheet(client, "platano")
        assert "Plantalo a más de 5 m de paredes y caños." in html


class TestSoilPh:
    def test_acid_lover_gets_the_pot_advice(self, client):
        html = sheet(client, "azalea")
        assert "Mejor en maceta con sustrato ácido" in html
        assert "Mejor en maceta con sustrato ácido" not in sheet(client, "tomate")

    def test_every_sheet_explains_how_to_check_ph(self, client):
        html = sheet(client, "lavanda")
        assert "¿Cómo sé el pH de mi suelo?" in html
        assert "7,5 a 8,3" in html
        assert "vinagre" in html and "bicarbonato" in html
        assert "vivero" in html
        assert "laboratorio" in html
