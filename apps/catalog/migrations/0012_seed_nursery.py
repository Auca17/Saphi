"""Seed the nursery ornamentals (labels photographed in a Mendoza garden
centre) and the cyclamen. Adds rows only: existing plants are never modified.
"""

from django.db import migrations

from apps.catalog.seed_data_nursery import PLANTS_NURSERY, plant_kwargs_nursery


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for entry in PLANTS_NURSERY:
        Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs_nursery(entry)
        )


def unseed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    names = [p["scientific_name"] for p in PLANTS_NURSERY]
    Plant.objects.filter(scientific_name__in=names).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0011_ceibo_toxicity"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
