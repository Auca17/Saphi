"""demo-v5 S8: plants grown for food keep a note naming the toxic part
(kernel, leaves, stems) but lose the "Tóxica" label, which scared beginners
away from a peach tree. Values are frozen (old, new); reverse restores them."""

from django.db import migrations

# scientific name -> (toxic_people, toxic_pets) before this migration
FLAGS = {
    "Prunus persica": (True, True),
    "Prunus armeniaca": (True, True),
    "Prunus domestica": (True, True),
    "Solanum lycopersicum": (False, True),
    "Solanum tuberosum": (False, True),
    "Solanum melongena": (False, True),
}


def _apply(apps, restore):
    Plant = apps.get_model("catalog", "Plant")
    for plant in Plant.objects.filter(scientific_name__in=FLAGS):
        people, pets = FLAGS[plant.scientific_name] if restore else (False, False)
        plant.toxic_people, plant.toxic_pets = people, pets
        plant.save(update_fields=["toxic_people", "toxic_pets"])


def forward(apps, schema_editor):
    _apply(apps, restore=False)


def backward(apps, schema_editor):
    _apply(apps, restore=True)


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0009_v5_catalog_fixes"),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
