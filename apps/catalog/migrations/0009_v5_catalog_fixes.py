"""demo-v5 (T3, S5 fixes 2, 4, 5 and 6): catalog corrections from the v5 audit.

- Sizes: pea, pole bean, spinach, arugula and maize footprints shrunk to
  their in-row spacing; rows (strawberry, onion, beet, radish, chard,
  parsley, pea, carrot) now fit their default count at the catalog spacing.
- Roots: tomato deeper; zapallo matches zapallito (taproot); beet and radish
  are swollen taproots, not tubers; Robinia, plane tree, olive and the
  grafted fruit trees have wide, shallower fibrous roots.
- Toxicity: Robinia (high), stone-fruit kernels, fig sap.
- Trees: ``years_to_adult`` (approximate) so the plan can say when a young
  tree reaches the canopy it draws.

Values are frozen here (old, new) instead of importing the seed modules, so
the migration keeps meaning the same thing when the seeds change later.
Only catalog rows change: user placements keep every stored override; the
ones without overrides follow the catalog size, as they always did.
Reverse restores the old values.
"""

from django.db import migrations

# scientific name -> {field: (old, new)}
FIELDS = {
    "Robinia pseudoacacia": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (150, 60),
        "root_depth_cm_max": (300, 150),
        "root_spread_cm_min": (200, 400),
        "root_spread_cm_max": (400, 1000),
        "toxic_people": (False, True),
        "toxic_pets": (False, True),
        "toxicity_note": ("", "La corteza, las hojas y las semillas son tóxicas si se comen."),
    },
    "Solanum lycopersicum": {"root_depth_cm_min": (30, 45), "root_depth_cm_max": (60, 120)},
    "Daucus carota subsp. sativus": {"spacing_cm": (7, 5)},
    "Allium cepa": {
        "spread_x_cm_min": (70, 120),
        "spread_x_cm_max": (70, 120),
        "spacing_cm": (10, 12),
    },
    "Zea mays": {
        "spread_x_cm_min": (40, 30),
        "spread_x_cm_max": (40, 30),
        "spread_y_cm_min": (40, 30),
        "spread_y_cm_max": (40, 30),
    },
    "Phaseolus vulgaris": {
        "spread_x_cm_min": (30, 20),
        "spread_x_cm_max": (30, 20),
        "spread_y_cm_min": (30, 20),
        "spread_y_cm_max": (30, 20),
    },
    "Fragaria × ananassa": {"spread_x_cm_min": (120, 240), "spread_x_cm_max": (120, 240)},
    "Cucurbita maxima": {
        "root_type": ("fasciculada", "pivotante"),
        "root_depth_cm_min": (45, 60),
        "root_depth_cm_max": (90, 150),
    },
    "Beta vulgaris var. cicla": {
        "spread_x_cm_min": (40, 90),
        "spread_x_cm_max": (40, 90),
        "spread_y_cm_min": (40, 30),
        "spread_y_cm_max": (40, 30),
        "spacing_cm": (20, 15),
    },
    "Petroselinum crispum": {
        "spread_x_cm_min": (30, 60),
        "spread_x_cm_max": (30, 60),
        "spread_y_cm_min": (30, 20),
        "spread_y_cm_max": (30, 20),
        "spacing_cm": (15, 10),
    },
    "Platanus × hispanica": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (100, 60),
        "root_depth_cm_max": (250, 150),
    },
    "Olea europaea": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (100, 60),
        "root_depth_cm_max": (300, 150),
    },
    "Ficus carica": {
        "toxicity_note": (
            "",
            "La savia blanca de hojas y ramas irrita la piel con "
            "el sol: usá guantes y manga larga al podarla.",
        )
    },
    "Punica granatum": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (100, 40),
        "root_depth_cm_max": (200, 120),
    },
    "Prunus armeniaca": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (80, 40),
        "root_depth_cm_max": (200, 120),
        "toxic_people": (False, True),
        "toxic_pets": (False, True),
        "toxicity_note": (
            "",
            "La fruta se come. La semilla de adentro del "
            "carozo, las hojas y los tallos son tóxicos si se "
            "mastican: no los dejes al alcance de chicos ni "
            "mascotas.",
        ),
    },
    "Prunus persica": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (80, 40),
        "root_depth_cm_max": (200, 120),
        "toxic_people": (False, True),
        "toxic_pets": (False, True),
        "toxicity_note": (
            "",
            "La fruta se come. La semilla de adentro del carozo, "
            "las hojas y los tallos son tóxicos si se mastican: "
            "no los dejes al alcance de chicos ni mascotas.",
        ),
    },
    "Prunus domestica": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (80, 40),
        "root_depth_cm_max": (200, 120),
        "toxic_people": (False, True),
        "toxic_pets": (False, True),
        "toxicity_note": (
            "",
            "La fruta se come. La semilla de adentro del "
            "carozo, las hojas y los tallos son tóxicos si se "
            "mastican: no los dejes al alcance de chicos ni "
            "mascotas.",
        ),
    },
    "Cydonia oblonga": {
        "root_type": ("pivotante", "fasciculada"),
        "root_depth_cm_min": (80, 40),
        "root_depth_cm_max": (200, 120),
    },
    "Spinacia oleracea": {
        "spread_x_cm_min": (25, 15),
        "spread_x_cm_max": (25, 15),
        "spread_y_cm_min": (25, 15),
        "spread_y_cm_max": (25, 15),
    },
    "Eruca vesicaria": {
        "spread_x_cm_min": (20, 12),
        "spread_x_cm_max": (20, 12),
        "spread_y_cm_min": (20, 12),
        "spread_y_cm_max": (20, 12),
    },
    "Raphanus sativus": {
        "spread_x_cm_min": (10, 60),
        "spread_x_cm_max": (10, 60),
        "root_type": ("tuberosa", "pivotante"),
    },
    "Beta vulgaris": {
        "spread_x_cm_min": (25, 80),
        "spread_x_cm_max": (25, 80),
        "spread_y_cm_min": (25, 20),
        "spread_y_cm_max": (25, 20),
        "root_type": ("tuberosa", "pivotante"),
    },
    "Pisum sativum": {
        "spread_x_cm_min": (30, 100),
        "spread_x_cm_max": (30, 100),
        "spread_y_cm_min": (30, 20),
        "spread_y_cm_max": (30, 20),
        "spacing_cm": (8, 5),
        "default_count": (None, 20),
    },
}

# scientific name -> sources keys added (removed on reverse)
SOURCES = {
    "Robinia pseudoacacia": {
        "toxicity": "Confianza alta: https://plants.ces.ncsu.edu/plants/robinia-pseudoacacia/"
    },
    "Ficus carica": {
        "toxicity": "Confianza alta: https://plants.ces.ncsu.edu/plants/ficus-carica/"
    },
    "Prunus armeniaca": {
        "toxicity": "Confianza media: https://plants.ces.ncsu.edu/plants/prunus-persica/"
    },
    "Prunus persica": {
        "toxicity": "Confianza media: https://plants.ces.ncsu.edu/plants/prunus-persica/"
    },
    "Prunus domestica": {
        "toxicity": "Confianza media: https://plants.ces.ncsu.edu/plants/prunus-persica/"
    },
}

YEARS_SRC = "Aproximado: años típicos hasta la copa adulta en un jardín, sin fuente propia."

# trees: years to reach the adult canopy (approximate)
YEARS = {
    "Erythrina crista-galli": 6,
    "Gleditsia triacanthos": 10,
    "Robinia pseudoacacia": 8,
    "Prosopis flexuosa": 15,
    "Geoffroea decorticans": 8,
    "Schinus areira": 10,
    "Ceiba speciosa": 12,
    "Juglans regia": 15,
    "Morus alba": 8,
    "Fraxinus excelsior": 12,
    "Platanus × hispanica": 15,
    "Olea europaea": 10,
    "Jacaranda mimosifolia": 10,
    "Melia azedarach": 6,
    "Ficus carica": 5,
    "Punica granatum": 5,
    "Prunus armeniaca": 6,
    "Prunus persica": 5,
    "Prunus domestica": 6,
    "Cydonia oblonga": 6,
}


def _apply(apps, idx):
    Plant = apps.get_model("catalog", "Plant")
    for plant in Plant.objects.filter(scientific_name__in=set(FIELDS) | set(YEARS)):
        sci = plant.scientific_name
        for name, values in FIELDS.get(sci, {}).items():
            setattr(plant, name, values[idx])
        added = dict(SOURCES.get(sci, {}))
        if sci in YEARS:
            plant.years_to_adult = YEARS[sci] if idx else None
            added["growth"] = YEARS_SRC
        if idx:
            plant.sources = {**plant.sources, **added}
        else:
            plant.sources = {k: v for k, v in plant.sources.items() if k not in added}
        plant.save()


def forward(apps, schema_editor):
    _apply(apps, 1)


def backward(apps, schema_editor):
    _apply(apps, 0)


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0008_plant_years_to_adult"),
    ]

    operations = [
        migrations.RunPython(forward, backward),
    ]
