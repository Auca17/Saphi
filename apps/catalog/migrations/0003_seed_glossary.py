"""Seed the glossary with beginner terms in Rioplatense Spanish."""

from django.db import migrations
from django.utils.text import slugify

from apps.catalog.seed_glossary import TERMS


def seed(apps, schema_editor):
    GlossaryTerm = apps.get_model("catalog", "GlossaryTerm")
    Plant = apps.get_model("catalog", "Plant")

    by_slug = {}
    for entry in TERMS:
        slug = slugify(entry["term"])
        term, _ = GlossaryTerm.objects.get_or_create(
            slug=slug,
            defaults={
                "term": entry["term"],
                "short_definition": entry["short"],
                "explanation": entry["expl"],
                "category": entry["cat"],
                "aliases": entry.get("aliases", []),
            },
        )
        by_slug[slug] = term

    for entry in TERMS:
        term = by_slug[slugify(entry["term"])]
        for other_slug in entry.get("rel", []):
            term.related_terms.add(by_slug[other_slug])
        for sci in entry.get("plants", []):
            plant = Plant.objects.filter(scientific_name=sci).first()
            if plant:
                term.related_plants.add(plant)


def unseed(apps, schema_editor):
    GlossaryTerm = apps.get_model("catalog", "GlossaryTerm")
    GlossaryTerm.objects.filter(slug__in=[slugify(t["term"]) for t in TERMS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0002_seed_catalog"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
