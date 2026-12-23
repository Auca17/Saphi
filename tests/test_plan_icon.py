"""The icon that names a plant on the plan (saphi_art/icon.py)."""

import json
import re
from pathlib import Path

import pytest

from saphi_art.descriptors import STAGES, species_keys
from saphi_art.icon import plant_icon, produce_keys
from saphi_art.render import measure_box


def test_kept_measures_match_the_drawings():
    kept = json.loads(Path("saphi_art/boxes.json").read_text(encoding="utf-8"))
    assert set(kept) == set(species_keys()), "run scripts/build_boxes.py"
    for i, key in enumerate(sorted(species_keys())):
        stage = STAGES[i % len(STAGES)]
        assert tuple(kept[key][stage]) == measure_box(key, stage), "run scripts/build_boxes.py"


@pytest.mark.parametrize("key", sorted(species_keys()))
def test_every_species_has_a_still_square_icon(key):
    box, svg = plant_icon(key)
    _x, _y, w, h = map(float, box.split())
    assert w == h and w > 0
    assert "<style" not in svg and "<svg" not in svg


def test_a_crop_is_its_produce_at_every_stage():
    assert plant_icon("solanum-lycopersicum", "brote") == plant_icon("solanum-lycopersicum")
    assert plant_icon("melia-azedarach", "brote") != plant_icon("melia-azedarach")


def test_inlined_gradients_never_share_a_name():
    ids = [i for k in produce_keys() for i in re.findall(r'id="([^"]+)"', plant_icon(k)[1])]
    assert ids and len(ids) == len(set(ids))


def test_flat_icons_need_no_gradients():
    for key in produce_keys():
        assert "url(" not in plant_icon(key, flat=True)[1], key
