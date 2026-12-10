"""First-run example spaces, seeded on request (BUILD.md: value in <5 min).

Both examples port the prototype's seeded spaces verbatim — same positions
and sizes — so the sandbox shows real rule-engine issues on first open.
Space defaults carry the Mendoza soil pH estimate and "manguera" irrigation.
"""

from datetime import timedelta

from django.utils import timezone

from apps.catalog.models import Plant

from .models import Placement, Space

GARDEN_NAME = "Frente de casa"
HARVEST_NAME = "Cantero elevado"

# (slug, x, y) — prototype "front" space, 400 x 600 cm.
GARDEN_PLANTS = [
    ("hortensia", 90, 100),
    ("lavanda", 200, 150),
    ("romero", 310, 230),
    ("agapanto", 90, 250),
    ("agapanto", 180, 275),
    ("salvia-mexicana", 285, 295),
    ("menta", 320, 400),
    ("flechilla", 120, 470),
    ("flechilla", 190, 500),
    ("lavanda", 270, 525),
]

# (slug, x, y, days since sowing) — prototype "bed" space, 120 x 300 x 40 cm.
HARVEST_PLANTS = [
    ("tomate", 35, 40, 62),
    ("albahaca", 88, 40, 40),
    ("tomate", 35, 125, 62),
    ("hinojo", 95, 140, 40),
    ("lechuga", 30, 215, 38),
    ("lechuga", 90, 215, 38),
    ("zanahoria", 60, 257, 50),
    ("cebolla", 60, 285, 50),
]


def seed_example(user, kind) -> Space:
    """Create the example space with its placements; idempotent per user+kind."""
    existing = Space.objects.filter(user=user, kind=kind).first()
    if existing is not None:
        return existing

    if kind == Space.Kind.HARVEST:
        space = Space.objects.create(
            user=user,
            kind=kind,
            name=HARVEST_NAME,
            width_cm=120,
            length_cm=300,
            depth_cm=40,
            cell_size_cm=10,
        )
        today = timezone.localdate()
        for slug, x, y, days in HARVEST_PLANTS:
            Placement.objects.create(
                space=space,
                plant=Plant.objects.get(slug=slug),
                x_cm=x,
                y_cm=y,
                planted_at=today - timedelta(days=days),
            )
        return space

    space = Space.objects.create(
        user=user,
        kind=kind,
        name=GARDEN_NAME,
        width_cm=400,
        length_cm=600,
        depth_cm=None,
        cell_size_cm=10,
    )
    for slug, x, y in GARDEN_PLANTS:
        Placement.objects.create(space=space, plant=Plant.objects.get(slug=slug), x_cm=x, y_cm=y)
    return space
