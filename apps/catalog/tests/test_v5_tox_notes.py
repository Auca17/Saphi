"""demo-v5 S8: plants we eat carry a note naming the toxic part, never a
"Tóxica" label; ornamentals keep the label, and every label names the part."""

import pytest

from apps.catalog.models import Plant

EDIBLE_WITH_TOXIC_PART = {
    "durazno": "carozo",
    "damasco": "carozo",
    "ciruelo": "carozo",
    "tomate": "hojas",
    "papa": "hojas",
    "berenjena": "hojas",
}

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(("slug", "part"), EDIBLE_WITH_TOXIC_PART.items())
def test_edible_plants_get_a_note_not_a_label(client, slug, part):
    plant = Plant.objects.get(slug=slug)
    assert plant.toxic_label == ""
    assert part in plant.toxicity_note
    html = client.get(f"/catalogo/{slug}/").content.decode()
    assert "Tóxica" not in html
    assert plant.toxicity_note.split(".")[0] in html


def test_catalog_card_of_a_fruit_tree_has_no_toxic_pill(client):
    html = client.get("/catalogo/", {"q": "durazno"}).content.decode()
    assert "Tóxica" not in html


@pytest.mark.parametrize("slug", ["paraiso", "acacia-blanca", "azalea", "hortensia"])
def test_ornamentals_keep_the_label(slug):
    assert Plant.objects.get(slug=slug).toxic_label


def test_every_toxic_label_says_which_part():
    for plant in Plant.objects.filter(toxic_people=True) | Plant.objects.filter(toxic_pets=True):
        assert plant.toxicity_note, plant.name
