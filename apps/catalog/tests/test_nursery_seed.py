"""Nursery ornamentals: what the shelf label says, plus toxicity."""

import pytest

from apps.catalog.models import Plant
from apps.catalog.seed_data_nursery import PLANTS_NURSERY, plant_kwargs_nursery

pytestmark = pytest.mark.django_db


def test_the_migrated_rows_match_the_seed_module():
    for entry in PLANTS_NURSERY:
        row = Plant.objects.get(scientific_name=entry["scientific_name"])
        for field, value in plant_kwargs_nursery(entry).items():
            got = getattr(row, field)
            if field in ("ph_min", "ph_max"):
                got = float(got)
            assert got == value, (row.slug, field)


def test_every_entry_names_its_sources():
    for entry in PLANTS_NURSERY:
        row = Plant.objects.get(scientific_name=entry["scientific_name"])
        assert row.sources["catalog"], row.slug
        if row.toxicity_note:
            assert row.sources["toxicity"].startswith("Confianza"), row.slug


def test_cyclamen_says_the_root_is_the_toxic_part():
    p = Plant.objects.get(slug="violeta-de-los-alpes")
    assert p.toxic_people and p.toxic_pets
    assert "raíz" in p.toxicity_note and "tubérculo" in p.toxicity_note


def test_boxwood_warns_pet_owners_only():
    p = Plant.objects.get(slug="buxus")
    assert p.toxic_pets and not p.toxic_people


@pytest.mark.parametrize("q", ["crataegus", "pyracantha"])
def test_firethorn_is_found_by_the_name_on_the_label(client, q):
    html = client.get("/catalogo/", {"q": q}, HTTP_HX_REQUEST="true").content.decode()
    assert "Crataegus" in html
