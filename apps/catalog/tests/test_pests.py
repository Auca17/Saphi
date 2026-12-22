"""Plant page questions about pests: how to recognize each one, what to do
(gentlest step first) and what kind of product to ask for."""

import re

import pytest

from apps.catalog.models import Plant
from apps.catalog.pests import PESTS, PLANT_PESTS, pests_for

pytestmark = pytest.mark.django_db

HEADING = "¿Qué la suele atacar?"
PRODUCT = "¿Qué veneno le pongo?"


def sheet(client, slug):
    return client.get(f"/catalogo/{slug}/").content.decode()


def test_every_entry_points_to_a_real_plant_and_pest():
    names = set(Plant.objects.values_list("scientific_name", flat=True))
    assert set(PLANT_PESTS) <= names
    for sci, (page, keys) in PLANT_PESTS.items():
        assert page, sci
        assert 1 <= len(keys) <= 3, sci
        assert len(set(keys)) == len(keys), sci
        assert set(keys) <= set(PESTS), sci


def test_every_pest_is_complete_and_sourced():
    used = {key for _page, keys in PLANT_PESTS.values() for key in keys}
    assert used == set(PESTS)
    for key, pest in PESTS.items():
        assert str(pest.name) and str(pest.signs), key
        assert len(pest.steps) >= 2, key
        assert str(pest.product), key
        assert pest.sources and all(url.startswith("https://") for url in pest.sources), key


def test_sheet_says_how_to_recognize_and_what_to_do(client):
    html = sheet(client, "tomate")
    assert HEADING in html
    for pest in pests_for(Plant.objects.get(slug="tomate")):
        assert str(pest.name) in html
        assert str(pest.signs) in html
        for step in pest.steps:
            assert str(step) in html
        assert str(pest.product) in html[html.index(PRODUCT) :]


def test_product_advice_is_safe_to_follow(client):
    html = sheet(client, "tomate")
    advice = html[html.index(PRODUCT) :]
    for words in ("Línea Jardín", "SENASA", "etiqueta", "floración", "antes de cosechar"):
        assert words in advice, words
    assert "antes de cosechar" not in sheet(client, "rosal")


def test_vine_sheet_carries_the_mendoza_moth_advice(client):
    html = sheet(client, "vid")
    assert "Polilla de la vid" in html
    assert "ISCAMEN" in html
    assert "racimos" in html


def test_plant_without_sourced_pests_says_so_instead_of_guessing(client):
    plant = Plant.objects.get(slug="jarilla")
    assert pests_for(plant) == []
    html = sheet(client, "jarilla")
    assert "Todavía no tenemos una fuente confiable" in html
    assert "¿Qué hago si la veo atacada?" not in html
    assert "Ninguno sin saber antes qué la ataca" in html


def test_never_recommends_home_made_nicotine_or_a_brand():
    text = " ".join(str(s) for p in PESTS.values() for s in (p.signs, p.product, *p.steps)).lower()
    assert not re.search(r"tabaco|nicotina|®|™", text)
