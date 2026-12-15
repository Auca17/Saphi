"""Fill the demo-v4 fields (sun hours, toxicity, walnut sensitivity, roots
near walls, "posible con condiciones") for the 42 species seeded before.

Only the new fields and the new ``sources`` keys are written; every other
value of an existing plant stays as it was. Reverse restores the defaults.
"""

from django.db import migrations

from apps.catalog.seed_data_v4 import EXTRA, EXTRA_DEFAULTS, EXTRA_SOURCE_KEYS, extra_fields


def fill(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for sci, entry in EXTRA.items():
        plant = Plant.objects.filter(scientific_name=sci).first()
        if plant is None:  # deleted by hand: nothing to fill
            continue
        fields, sources = extra_fields(entry)
        for name, value in fields.items():
            setattr(plant, name, value)
        plant.sources = {**plant.sources, **sources}
        plant.save()


def unfill(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for plant in Plant.objects.filter(scientific_name__in=list(EXTRA)):
        for name, value in EXTRA_DEFAULTS.items():
            setattr(plant, name, list(value) if isinstance(value, list) else value)
        plant.sources = {k: v for k, v in plant.sources.items() if k not in EXTRA_SOURCE_KEYS}
        plant.save()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0005_v4_plant_fields"),
    ]

    operations = [
        migrations.RunPython(fill, unfill),
    ]
