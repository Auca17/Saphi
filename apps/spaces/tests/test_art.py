"""Plant art integration: every catalog species resolves to a saphi_art key
and the embeddable fragments are produced for the sandbox and roots view."""

import pytest

from apps.catalog.models import Plant
from saphi_art import root_frag, species_keys

pytestmark = pytest.mark.django_db


def test_every_plant_has_art():
    missing = [p.slug for p in Plant.objects.all() if p.art_key not in species_keys()]
    assert missing == []


def test_art_key_strips_subspecies():
    carrot = Plant.objects.get(scientific_name="Daucus carota subsp. sativus")
    assert carrot.art_key == "daucus-carota"


def test_growth_strip_highlights_current_stage():
    from apps.art.templatetags.art_tags import growth_strip

    out = growth_strip("solanum-lycopersicum", current="flor")
    assert 'class="strip-on"' in out or "--leaf" in out
    assert "Tomate" in out  # still has its aria label


def test_root_frag_metrics():
    frag = root_frag("daucus-carota", "fruto")
    assert frag["depth_px"] > 0 and frag["spread_px"] > 0
    assert "<g" in frag["svg"] and "path" in frag["svg"]


def test_plant_dict_carries_its_icon():
    from apps.spaces.serializers import plant_dict

    crop = plant_dict(Plant.objects.filter(kind="harvest").first())
    assert crop["icon"]["box"] == "0 0 64 64" and "<path" in crop["icon"]["svg"]
    # an ornamental is its side drawing, cropped: sent once
    other = plant_dict(Plant.objects.filter(kind="garden").first())
    assert len(other["icon"]["box"].split()) == 4 and "svg" not in other["icon"]
