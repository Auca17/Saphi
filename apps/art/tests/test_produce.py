"""Produce icons: every edible crop has one, and the files match the script."""

import importlib.util
from pathlib import Path

import pytest
from django.conf import settings
from django.template import Context, Template

from apps.catalog.models import Plant

ICONS = Path(settings.BASE_DIR) / "static/produce"


def _render(key):
    return Template("{% load art_tags %}{% produce_icon k 40 %}").render(Context({"k": key}))


@pytest.mark.django_db
def test_every_crop_has_an_icon():
    keys = {p.art_key for p in Plant.objects.filter(kind=Plant.Kind.HARVEST)}
    assert keys == {p.stem for p in ICONS.glob("*.svg")}


def test_files_are_what_the_script_draws():
    path = Path(settings.BASE_DIR) / "scripts/build_produce.py"
    spec = importlib.util.spec_from_file_location("build_produce", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    for key in script.ICONS:
        assert (ICONS / f"{key}.svg").read_text(encoding="utf-8") == script.render(key), key


def test_crop_is_a_file_and_ornamental_keeps_its_plant():
    assert "produce/solanum-lycopersicum" in _render("solanum-lycopersicum")
    assert 'alt=""' in _render("solanum-lycopersicum")
    assert _render("lavandula-angustifolia").startswith("<svg")
    assert _render("no-such-plant") == ""
