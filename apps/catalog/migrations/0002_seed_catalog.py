"""Seed the catalog with the 23 species and 6 pair relations from the prototype."""

from django.db import migrations

from apps.catalog.seed_data import PLANTS, RELATIONS, plant_kwargs


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    PairRelation = apps.get_model("catalog", "PairRelation")

    by_sci = {}
    for entry in PLANTS:
        plant, _ = Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs(entry)
        )
        by_sci[entry["scientific_name"]] = plant

    for a, b, kind, reason, confidence in RELATIONS:
        pa, pb = sorted((by_sci[a], by_sci[b]), key=lambda p: p.pk)
        PairRelation.objects.get_or_create(
            plant_a=pa,
            plant_b=pb,
            defaults={"kind": kind, "reason": reason, "confidence": confidence},
        )


def unseed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    Plant.objects.filter(scientific_name__in=[p["scientific_name"] for p in PLANTS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
