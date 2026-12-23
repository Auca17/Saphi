"""Seed the plants of the second nursery round identified later. Adds the
rows of ``PLANTS_VIVERO`` that are still missing; on a new database 0014 has
already created them all, so this does nothing.
"""

from django.db import migrations

from apps.catalog.seed_data_vivero import PLANTS_VIVERO, plant_kwargs_vivero


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for entry in PLANTS_VIVERO:
        Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs_vivero(entry)
        )


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0014_seed_vivero"),
    ]

    # Going back past 0014 removes them.
    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
