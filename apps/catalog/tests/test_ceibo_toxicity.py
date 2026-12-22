"""Migration 0011: the ceibo (Erythrina crista-galli) is an ornamental tree
whose seeds carry curare-like alkaloids, so it gets the "Tóxica" label and a
note naming the seeds, like the other ornamentals (paraíso, azalea)."""

import importlib

import pytest

from apps.catalog.models import Plant

pytestmark = pytest.mark.django_db

migration = importlib.import_module("apps.catalog.migrations.0011_ceibo_toxicity")


def ceibo():
    return Plant.objects.get(scientific_name="Erythrina crista-galli")


def test_ceibo_is_toxic_for_kids_and_pets():
    p = ceibo()
    assert p.toxic_people and p.toxic_pets
    assert p.toxic_label


def test_ceibo_note_names_the_seeds():
    assert "semillas" in ceibo().toxicity_note


def test_ceibo_toxicity_is_sourced():
    assert ceibo().sources["toxicity"].startswith("Confianza media")


def test_other_plants_are_untouched():
    assert list(migration.CHANGES) == ["Erythrina crista-galli"]


def test_reverse_restores_the_previous_values():
    from django.apps import apps as global_apps

    migration.backward(global_apps, None)
    p = ceibo()
    assert not p.toxic_people and not p.toxic_pets
    assert p.toxicity_note == ""
    assert "toxicity" not in p.sources
