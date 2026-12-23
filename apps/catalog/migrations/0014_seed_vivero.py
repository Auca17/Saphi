"""Seed the second nursery round (plants photographed in a Mendoza garden
centre). Adds rows only: existing plants are never modified.
"""

from django.db import migrations

from apps.catalog.seed_data_vivero import PLANTS_VIVERO, plant_kwargs_vivero


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for entry in PLANTS_VIVERO:
        Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs_vivero(entry)
        )


def unseed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    names = [p["scientific_name"] for p in PLANTS_VIVERO]
    Plant.objects.filter(scientific_name__in=names).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0013_saved_plant"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
