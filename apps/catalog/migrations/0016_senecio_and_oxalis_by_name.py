"""Two labels of the second nursery round looked up by name: adds Senecio and
turns Oxalis into the species sold under that name in Argentina. The row is
updated in place, so plants already on a plan stay where they are.
"""

from django.db import migrations

from apps.catalog.seed_data_vivero import PLANTS_VIVERO, plant_kwargs_vivero

BY_NAME = {p["scientific_name"]: p for p in PLANTS_VIVERO}


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    old = Plant.objects.filter(scientific_name="Oxalis spiralis").first()
    if old and not Plant.objects.filter(scientific_name="Oxalis triangularis").exists():
        for field, value in plant_kwargs_vivero(BY_NAME["Oxalis triangularis"]).items():
            setattr(old, field, value)
        old.scientific_name = "Oxalis triangularis"
        old.save()
    for name in ("Oxalis triangularis", "Jacobaea maritima"):
        Plant.objects.get_or_create(
            scientific_name=name, defaults=plant_kwargs_vivero(BY_NAME[name])
        )


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0015_seed_vivero_named"),
    ]

    # Going back past 0014 removes them.
    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
