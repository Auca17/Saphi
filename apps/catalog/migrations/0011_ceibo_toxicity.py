"""The ceibo (Erythrina crista-galli) is an ornamental tree whose seeds carry
curare-like alkaloids, so it gets the "Tóxica" label and a note naming the
seeds, like the other ornamentals (paraíso, azalea). Values are frozen;
reverse restores them (no label, no note, no toxicity source)."""

from django.db import migrations

NOTE = "Las semillas de las chauchas son tóxicas si se comen, y la corteza también."
SOURCE = (
    "Confianza media: alcaloides de Erythrina concentrados en las semillas — "
    "USDA Phytochemical DB (https://phytochem.nal.usda.gov/node/5434), "
    "Plants For A Future (https://temperate.theferns.info/plant/Erythrina+crista-galli). "
    "Sin estudio clínico específico de la especie."
)

# scientific name -> (toxic_people, toxic_pets, toxicity_note) after this migration
CHANGES = {
    "Erythrina crista-galli": (True, True, NOTE),
}


def forward(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for plant in Plant.objects.filter(scientific_name__in=CHANGES):
        plant.toxic_people, plant.toxic_pets, plant.toxicity_note = CHANGES[plant.scientific_name]
        plant.sources = {**plant.sources, "toxicity": SOURCE}
        plant.save(update_fields=["toxic_people", "toxic_pets", "toxicity_note", "sources"])


def backward(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    for plant in Plant.objects.filter(scientific_name__in=CHANGES):
        plant.toxic_people, plant.toxic_pets, plant.toxicity_note = False, False, ""
        plant.sources = {k: v for k, v in plant.sources.items() if k != "toxicity"}
        plant.save(update_fields=["toxic_people", "toxic_pets", "toxicity_note", "sources"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0010_v5_edible_toxicity_notes"),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
