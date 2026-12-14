"""Seed 19 species common in Cuyo/NOA gardens and their pair relations (demo-v3, S9).

Adds rows only: existing plants are looked up, never modified.
"""

from django.db import migrations

from apps.catalog.seed_data_ar import PLANTS_AR, RELATIONS_AR, plant_kwargs_ar


def seed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    PairRelation = apps.get_model("catalog", "PairRelation")

    for entry in PLANTS_AR:
        Plant.objects.get_or_create(
            scientific_name=entry["scientific_name"], defaults=plant_kwargs_ar(entry)
        )

    for a, b, kind, reason, confidence, source in RELATIONS_AR:
        pa, pb = sorted(
            (Plant.objects.get(scientific_name=a), Plant.objects.get(scientific_name=b)),
            key=lambda p: p.pk,
        )
        PairRelation.objects.get_or_create(
            plant_a=pa,
            plant_b=pb,
            defaults={
                "kind": kind,
                "reason": reason,
                "confidence": confidence,
                "source": source[:200],
            },
        )


def unseed(apps, schema_editor):
    Plant = apps.get_model("catalog", "Plant")
    Plant.objects.filter(scientific_name__in=[p["scientific_name"] for p in PLANTS_AR]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0003_seed_glossary"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
