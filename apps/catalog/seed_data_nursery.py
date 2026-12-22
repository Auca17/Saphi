"""Nursery ornamentals: the plants a beginner in Mendoza finds labelled in a
garden centre (photos of the shelf labels, December 2026) plus the cyclamen,
the first species whose toxic part is underground.

Same entry format as ``PLANTS_V4``. Light, watering and growth follow the
label; sizes and toxicity follow the sources below. Names are the ones on
sale: "Crataegus" on a label is a Pyracantha.
"""

from apps.catalog.seed_data_v4 import plant_kwargs_v4

SOURCES = {
    "ncstate_hibiscus": "https://plants.ces.ncsu.edu/plants/all/hibiscus-rosa-sinensis/",
    "ufifas_hibiscus": "https://hort.ifas.ufl.edu/shrubs/HIBROSA.PDF",
    "ncstate_euonymus": "https://plants.ces.ncsu.edu/plants/all/euonymus-japonicus/",
    "clemson_euonymus": "https://hgic.clemson.edu/factsheet/euonymus/",
    "aspca_boxwood": "https://www.aspca.org/node/4663",
    "poison_boxwood": "https://www.poison.org/articles/how-safe-are-boxwood-plants-213",
    "clemson_roses": "https://hgic.clemson.edu/factsheet/growing-roses/",
    "aspca_rose": "https://www.aspca.org/pet-care/aspca-poison-control/toxic-and-non-toxic-plants/rose",
    "unc_pyracantha": "https://revistas.unc.edu.ar/index.php/BSAB/article/download/24970/28519/79458",
    "ufifas_mandevilla": "https://gardeningsolutions.ifas.ufl.edu/plants/ornamentals/mandevilla/",
    "clemson_mandevilla": "https://hgic.clemson.edu/factsheet/mandevilla/",
    "rhs_golden_privet": "https://www.rhs.org.uk/plants/78015/golden-privet/details",
    "ncstate_cyclamen": "https://plants.ces.ncsu.edu/plants/cyclamen/",
    "aspca_cyclamen": "https://www.aspca.org/pet-care/aspca-poison-control/toxic-and-non-toxic-plants/cyclamen",
    "psu_cyclamen": "https://extension.psu.edu/hardy-cyclamen-for-the-home-garden",
}


def _toxic(level, *keys):
    return f"Confianza {level}: " + " ".join(SOURCES[k] for k in keys)


def _entry(
    name, name_en, g, sci, family, height, spread, water, ph, color, emoji, roots, src, v4, **kw
):
    entry = {
        "name": name,
        "name_en": name_en,
        "g": g,
        "scientific_name": sci,
        "family": family,
        "kind": "garden",
        "height": height,
        "spread_x": spread,
        "spread_y": spread,
        "spacing_cm": spread,
        "sun": "full",
        "water": water,
        "ph": ph,
        "lifecycle": "shrub",
        "rarity": 1,
        "color": color,
        "emoji": emoji,
        "flags": {},
        "roots": (*roots, True),
        "sources": [SOURCES[k] for k in src],
        "v4": v4,
    }
    entry.update(kw)
    return entry


PLANTS_NURSERY = [
    _entry(
        "Rosa china",
        "Chinese hibiscus",
        "f",
        "Hibiscus rosa-sinensis",
        "Malvaceae",
        200,
        150,
        5,
        (6.0, 7.0),
        "#D8342F",
        "🌺",
        ("fasciculada", (40, 80), (60, 120)),
        ("ncstate_hibiscus", "ufifas_hibiscus"),
        {"sun": (4, 6, False)},
        traits=["frostTender"],
        flags={"pollinator": True},
    ),
    _entry(
        "Evónimo dorado",
        "Golden euonymus",
        "m",
        "Euonymus japonicus",
        "Celastraceae",
        200,
        120,
        5,
        (6.0, 8.0),
        "#D9BE3C",
        "🌿",
        ("fasciculada", (30, 60), (50, 100)),
        ("ncstate_euonymus", "clemson_euonymus"),
        {
            "sun": (4, 6, False),
            "people": True,
            "pets": True,
            "note": "Las hojas y los frutos caen mal si se comen.",
            "toxicity_src": _toxic("media", "ncstate_euonymus"),
        },
    ),
    _entry(
        "Buxus",
        "Boxwood",
        "m",
        "Buxus sempervirens",
        "Buxaceae",
        100,
        80,
        4,
        (6.5, 8.0),
        "#5E8F35",
        "🌳",
        ("fasciculada", (20, 40), (40, 80)),
        ("aspca_boxwood", "poison_boxwood"),
        {
            "sun": (4, 6, False),
            "pets": True,
            "note": "Las hojas son tóxicas para perros, gatos y caballos si las comen.",
            "toxicity_src": _toxic("alta", "aspca_boxwood", "poison_boxwood"),
        },
        spacing_cm=60,
    ),
    _entry(
        "Rosal",
        "Rose",
        "m",
        "Rosa × hybrida",
        "Rosaceae",
        150,
        100,
        5,
        (6.0, 7.0),
        "#D9588F",
        "🌹",
        ("pivotante", (45, 90), (40, 90)),
        ("clemson_roses", "aspca_rose"),
        {"sun": (6, 8, False)},
        flags={"pollinator": True},
    ),
    _entry(
        "Crataegus",
        "Firethorn",
        "m",
        "Pyracantha crenatoserrata",
        "Rosaceae",
        300,
        250,
        4,
        (6.0, 8.0),
        "#D8502A",
        "🌿",
        ("fasciculada", (50, 100), (100, 200)),
        ("unc_pyracantha",),
        {"sun": (6, 8, False)},
        spacing_cm=150,
        flags={"pollinator": True},
    ),
    _entry(
        "Dipladenia",
        "Mandevilla",
        "f",
        "Mandevilla sanderi",
        "Apocynaceae",
        200,
        90,
        5,
        (6.0, 7.0),
        "#E0608C",
        "🌸",
        ("tuberosa", (25, 50), (30, 60)),
        ("ufifas_mandevilla", "clemson_mandevilla"),
        {
            "sun": (3, 6, False),
            "people": True,
            "pets": True,
            "note": "La savia blanca irrita la piel y puede caer mal si se traga: "
            "usá guantes al podarla.",
            "toxicity_src": _toxic("media", "ufifas_mandevilla", "clemson_mandevilla"),
        },
        lifecycle="climber",
        traits=["frostTender"],
    ),
    _entry(
        "Ligustrina dorada",
        "Golden privet",
        "f",
        "Ligustrum ovalifolium",
        "Oleaceae",
        300,
        250,
        5,
        (6.0, 8.0),
        "#D2BE3A",
        "🌿",
        ("fasciculada", (40, 80), (80, 200)),
        ("rhs_golden_privet",),
        {
            "sun": (4, 6, False),
            "people": True,
            "pets": True,
            "note": "Las bolitas negras y las hojas caen mal si se comen.",
            "toxicity_src": _toxic("media", "rhs_golden_privet"),
        },
        spacing_cm=100,
    ),
    _entry(
        "Violeta de los Alpes",
        "Cyclamen",
        "f",
        "Cyclamen persicum",
        "Primulaceae",
        20,
        25,
        5,
        (6.0, 7.0),
        "#C2447E",
        "🌸",
        ("tuberosa", (8, 15), (10, 20)),
        ("ncstate_cyclamen", "psu_cyclamen"),
        {
            "sun": (2, 4, False),
            "shade": True,
            "people": True,
            "pets": True,
            "note": "La raíz (el tubérculo) es la parte más tóxica si se come. "
            "Cuidado con perros que escarban.",
            "toxicity_src": _toxic("alta", "aspca_cyclamen", "ncstate_cyclamen"),
        },
        sun="partial",
        lifecycle="perennial",
        traits=["frostTender"],
    ),
]


def plant_kwargs_nursery(entry):
    """Model field values for a ``PLANTS_NURSERY`` entry."""
    return plant_kwargs_v4(entry)
