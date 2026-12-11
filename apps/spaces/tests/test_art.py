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


def test_plant_dict_carries_top_marker():
    from apps.spaces.serializers import plant_dict
    from saphi_art.topview import TOP_D

    d = plant_dict(Plant.objects.first())
    assert d["marker_top"], "sandbox markers need a top-down drawing"
    assert d["top_viewbox"] == [TOP_D, TOP_D]
