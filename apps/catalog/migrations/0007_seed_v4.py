"""Seed 23 species for demo-v4 (S1 trees, S4 catalog): the common Mendoza
trees (nogal, morera, fresno, plátano, olivo, jacarandá, paraíso, the fruit
trees) plus part-sun vegetables, blueberry and the grapevine.

Adds rows only: existing plants are looked up, never modified.
"""

from django.db import migrations

from apps.catalog.seed_data_v4 import PLANTS_V4, plant_kwargs_v4


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for entry in PLANTS_V4:
        Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs_v4(entry)
        )


def unseed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    Plant.objects.filter(scientific_name__in=[p["scientific_name"] for p in PLANTS_V4]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0006_v4_plant_data"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
