"""Second nursery round: the plants photographed on the shelves."""

import pytest

from apps.catalog.models import Plant
from apps.catalog.seed_data_vivero import PLANTS_VIVERO, YEARS_VIVERO, plant_kwargs_vivero

pytestmark = pytest.mark.django_db


def test_the_migrated_rows_match_the_seed_module():
    for entry in PLANTS_VIVERO:
        row = Plant.objects.get(scientific_name=entry["scientific_name"])
        for field, value in plant_kwargs_vivero(entry).items():
            got = getattr(row, field)
            if field in ("ph_min", "ph_max"):
                got = float(got)
            assert got == value, (row.slug, field)


def test_every_plant_is_sourced_and_fits_its_fields():
    for entry in PLANTS_VIVERO:
        row = Plant.objects.get(scientific_name=entry["scientific_name"])
        assert all(url.startswith("https://") for url in row.sources["catalog"]), row.slug
        assert row.sources["catalog"], row.slug
        assert len(row.toxicity_note) <= 200, row.slug
        if row.toxicity_note:
            assert "https://" in row.sources["toxicity"], row.slug
        if row.local_tips:
            assert row.sources["local"], row.slug


def test_a_plant_marked_toxic_always_says_which_part_or_effect():
    toxic = Plant.objects.filter(
        scientific_name__in=[p["scientific_name"] for p in PLANTS_VIVERO]
    ).exclude(toxic_people=False, toxic_pets=False)
    assert toxic.count() > 20
    assert not toxic.filter(toxicity_note="").exists()


def test_oleander_is_the_loudest_warning():
    p = Plant.objects.get(slug="laurel-de-flor")
    assert p.toxic_people and p.toxic_pets
    assert "mortal" in p.toxicity_note


def test_indoor_plants_say_they_need_a_roof():
    for slug in ("monstera", "potus", "ficus-lyrata", "sansevieria", "pachira"):
        p = Plant.objects.get(slug=slug)
        assert p.local_fit == "conditions" and "frostTender" in p.traits, slug
        assert any("bajo techo" in tip for tip in p.local_tips), slug


def test_slow_plants_say_how_long_they_take():
    for sci, years in YEARS_VIVERO.items():
        assert Plant.objects.get(scientific_name=sci).years_to_adult == years


@pytest.mark.parametrize("q", ["potus", "epipremnum", "malvon", "laurel de flor"])
def test_found_by_the_name_on_the_label(client, q):
    html = client.get("/catalogo/", {"q": q}, HTTP_HX_REQUEST="true").content.decode()
    assert "cat-art" in html
