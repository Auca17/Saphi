"""demo-v4 plant data: sun hours, afternoon shade, toxicity, root reach,
walnut sensitivity and the "how to make it work here" steps.

Values come from the v4 research notes (sources below, full table in
docs/plants-sources.md). Only data the research marks as well sourced
(alta/media) is stated as fact; conservative stand-ins for missing or
weak data are flagged ``APPROX`` in the plant's ``sources`` dict, the same
way root ranges already are.

``EXTRA`` is keyed by scientific name so migrations can update existing
rows without touching anything else; ``extra_fields`` turns an entry into
model field values plus the ``sources`` keys to merge.
"""

SOURCES = {
    "uc_placer": "https://ucanr.edu/site/uc-master-gardeners-placer-county/article/growing-vegetables-less-6-hours-sun",
    "iowa_shade": "https://yardandgarden.extension.iastate.edu/how-to/growing-edible-plants-shady-areas",
    "uw_walnut": "https://hort.extension.wisc.edu/articles/black-walnut-toxicity/",
    "mdpi_walnut": "https://www.mdpi.com/2077-0472/11/8/784",
    "ucmarin_walnut": "https://ucanr.edu/site/uc-marin-master-gardeners/documents/walnut",
    "aspca_chinaberry": "https://www.aspca.org/pet-care/animal-poison-control/toxic-and-non-toxic-plants/chinaberry-tree",
    "ncstate_melia": "https://plants.ces.ncsu.edu/plants/all/melia-azedarach/",
    "rhs_trees": "https://www.rhs.org.uk/plants/types/trees/near-buildings",
    "mza_plan": "https://www.mendoza.gov.ar/wp-content/uploads/sites/32/2018/06/Plan-de-Forestaci%C3%B3n-y-Reforestaci%C3%B3n-Urbana.pdf",
    "sandiego_trees": "https://www.sandiego.gov/sites/default/files/street-tree-selection-guide.pdf",
    "ufifas_mulberry": "https://mail.growables.org/information/TropicalFruit/documents/MulberryWhiteFruitlessEdis.pdf",
    "ufifas_jacaranda": "https://webarchive.library.unt.edu/eot2008/20090116081049/http:/hort.ifas.ufl.edu/trees/JACMIMA.pdf",
    "fao_salt": "https://www.fao.org/4/Y4263E/y4263e0e.htm",
    "mapa_chlorosis": "https://www.mapa.gob.es/ministerio/pags/biblioteca/revistas/pdf_REA/REA_1969_05_145_146.pdf",
    "umass_strawberry": "https://www.umass.edu/agriculture-food-environment/fruit/ne-small-fruit-management-guide/strawberries",
    "losandes_strawberry": "https://www.losandes.com.ar/fincas/frutillas-avanzan-inversiones-para-la-produccion-hidroponica",
    "sagyp_strawberry": "https://www.argentina.gob.ar/sites/default/files/sagyp-informe-produccion-frutilla-enero-2023.pdf",
    "osu_acid": "https://extension.oregonstate.edu/catalog/pub/ec1560",
    "uconn_hydrangea": "https://homegarden-cahnr.media.uconn.edu/wp-content/uploads/sites/3479/2023/09/Some-like-it-acidic-9-11-23-HT.pdf",
    "losandes_mulberry": "https://www.losandes.com.ar/infodatos-casi-la-mitad-de-los-arboles-que-hay-en-mendoza-son-moreras",
    "ncstate_robinia": "https://plants.ces.ncsu.edu/plants/robinia-pseudoacacia/",
    "ncstate_peach": "https://plants.ces.ncsu.edu/plants/prunus-persica/",
    "ncstate_fig": "https://plants.ces.ncsu.edu/plants/ficus-carica/",
}

APPROX = "Aproximado: sin fuente verificada, valor conservador para Mendoza."
SUN_APPROX = "Aproximado: horas de sol por categoría general (pleno sol 6–8 h), sin fuente propia."
WALLS_SRC = (
    "Aproximado: distancia orientativa (confianza baja). Las raíces van hacia el agua y "
    "se meten en caños con pérdidas: " + SOURCES["rhs_trees"]
)
JUGLONE_SRC = (
    "Sensible a la juglona del nogal: evidencia alta para el nogal negro y media para el "
    f"nogal común. {SOURCES['uw_walnut']} {SOURCES['mdpi_walnut']}"
)
SUN_SRC = [SOURCES["uc_placer"], SOURCES["iowa_shade"]]

# Pet toxicity of solanaceous leaves (tomato, eggplant, potato): mild,
# leaves and stems only; the research marks it "media".
SOLANINE_NOTE = "Las hojas y los tallos (no el fruto maduro) caen mal si los mastican."

# demo-v5 (S4): stone-fruit kernels (amygdalin). The fruit is food; the seed
# inside the pit, the leaves and the stems are not. NC State lists Prunus
# persica as medium severity; apricot and plum share the genus (media).
KERNEL_NOTE = (
    "La fruta se come. La semilla de adentro del carozo, las hojas y los tallos son "
    "tóxicos si se mastican: no los dejes al alcance de chicos ni mascotas."
)
KERNEL_SRC = f"Confianza media: {SOURCES['ncstate_peach']}"

STRAWBERRY_TIPS = [
    "En maceta o cantero elevado (de 20 a 30 cm o más) con sustrato para frutales o "
    "arándanos, no con la tierra del patio.",
    "Un lugar con sol de mañana, de 4 a 6 h, y sombra de tarde. En verano, media sombra "
    "del 35 al 50 %.",
    "Riego por goteo seguido, con agua de red, y mulch (paja o plástico negro) para "
    "guardar la humedad.",
    "Plantala entre febrero y mayo. Mejor variedades de día neutro, como San Andreas o Albion.",
    "Es muy sensible a la sal: no uses agua de pozo ni tierra salitrosa.",
    "Si las hojas amarillean entre las nervaduras, le falta hierro por el pH alto: usá "
    "quelato de hierro o sustrato ácido.",
]
ACID_POT_TIP = (
    "La tierra de Mendoza es alcalina (pH 7,5 a 8,3) y {name} la quiere ácida (pH {ph}): "
    "mejor en maceta con sustrato ácido."
)
SULFUR_TIP = "Corregir el suelo con azufre es lento, y en tierra con cal casi no funciona."
AFTERNOON_SHADE_TIP = "Dale sombra de tarde en verano."

# scientific name -> v4 values. Keys:
#   sun: (min h, ideal h, sourced?)   shade: afternoon shade helps
#   people/pets/note: toxicity        sensitive: held back by walnut juglone
#   walls: cm from walls and pipes    fit/tips: "posible con condiciones"
EXTRA = {
    # --- Prototype catalog (migration 0002) ---------------------------------
    "Lavandula angustifolia": {"sun": (6, 8, False)},
    "Salvia rosmarinus": {"sun": (6, 8, False)},
    "Hydrangea macrophylla": {
        "sun": (3, 6, False),
        "shade": True,
        "pets": True,
        "note": "Las hojas y las flores caen mal a perros y gatos si las mastican.",
        "fit": "conditions",
        "tips": [
            ACID_POT_TIP.format(name="la hortensia", ph="4,5 a 6"),
            "En suelo alcalino da flor rosa y las hojas se ponen amarillas.",
            AFTERNOON_SHADE_TIP,
        ],
        "local_src": [SOURCES["uconn_hydrangea"]],
    },
    "Agapanthus praecox": {"sun": (4, 6, False)},
    "Salvia leucantha": {"sun": (6, 8, False)},
    "Mentha spicata": {"sun": (2, 4, True)},
    "Nassella tenuissima": {"sun": (6, 8, False)},
    "Rhododendron simsii": {
        "sun": (3, 6, False),
        "shade": True,
        "people": True,
        "pets": True,
        "note": "Toda la planta es tóxica si se come: hojas, flores y néctar.",
        "sensitive": True,
        "fit": "conditions",
        "tips": [
            ACID_POT_TIP.format(name="la azalea", ph="4,5 a 5,5"),
            SULFUR_TIP,
            AFTERNOON_SHADE_TIP,
        ],
        "local_src": [SOURCES["osu_acid"]],
    },
    "Passiflora caerulea": {"sun": (6, 8, False)},
    # Ceibo seeds: Erythrina alkaloids (migration 0011 freezes these values).
    "Erythrina crista-galli": {
        "sun": (6, 8, False),
        "people": True,
        "pets": True,
        "note": "Las semillas de las chauchas son tóxicas si se comen, y la corteza también.",
        "toxicity_src": (
            "Confianza media: alcaloides de Erythrina concentrados en las semillas — "
            "USDA Phytochemical DB (https://phytochem.nal.usda.gov/node/5434), "
            "Plants For A Future (https://temperate.theferns.info/plant/Erythrina+crista-galli). "
            "Sin estudio clínico específico de la especie."
        ),
    },
    "Gleditsia triacanthos": {"sun": (6, 8, False)},
    "Robinia pseudoacacia": {
        "sun": (6, 8, False),
        "people": True,
        "pets": True,
        "note": "La corteza, las hojas y las semillas son tóxicas si se comen.",
        "toxicity_src": f"Confianza alta: {SOURCES['ncstate_robinia']}",
    },
    "Solanum lycopersicum": {
        "sun": (6, 8, True),
        "note": SOLANINE_NOTE,
        "sensitive": True,
    },
    "Ocimum basilicum": {"sun": (3, 6, True)},
    "Lactuca sativa": {"sun": (3, 6, True), "shade": True},
    "Daucus carota subsp. sativus": {"sun": (4, 6, True)},
    "Allium cepa": {"sun": (6, 8, False)},
    "Capsicum annuum": {"sun": (6, 8, True), "sensitive": True},
    "Cucurbita pepo": {"sun": (6, 8, True)},
    "Zea mays": {"sun": (6, 8, True)},
    "Phaseolus vulgaris": {"sun": (3, 6, True)},
    "Foeniculum vulgare": {"sun": (6, 8, False)},
    "Fragaria × ananassa": {
        "sun": (4, 6, True),
        "shade": True,
        "sensitive": True,
        "fit": "conditions",
        "tips": STRAWBERRY_TIPS,
        "local_src": [
            SOURCES["losandes_strawberry"],
            SOURCES["sagyp_strawberry"],
            SOURCES["fao_salt"],
            SOURCES["umass_strawberry"],
        ],
    },
    # --- Argentine extension (migration 0004) -------------------------------
    "Larrea divaricata": {"sun": (6, 8, False)},
    "Bulnesia retama": {"sun": (6, 8, False)},
    "Prosopis flexuosa": {"sun": (6, 8, False)},
    "Geoffroea decorticans": {"sun": (6, 8, False)},
    "Schinus areira": {"sun": (6, 8, False), "walls": 500},
    "Ceiba speciosa": {"sun": (6, 8, False)},
    "Leucostele terscheckii": {"sun": (6, 8, False)},
    "Atriplex lampa": {"sun": (6, 8, False)},
    "Glandularia perakii": {"sun": (6, 8, False)},
    "Salvia gilliesii": {"sun": (6, 8, False)},
    "Opuntia ficus-indica": {"sun": (6, 8, False)},
    "Capsicum baccatum": {"sun": (6, 8, True), "sensitive": True},
    "Solanum melongena": {
        "sun": (6, 8, True),
        "note": SOLANINE_NOTE,
        "sensitive": True,
    },
    "Cucurbita maxima": {"sun": (6, 8, True)},
    "Beta vulgaris var. cicla": {"sun": (3, 6, True), "shade": True},
    "Petroselinum crispum": {"sun": (3, 6, True), "shade": True},
    "Origanum vulgare": {"sun": (6, 8, False)},
    "Thymus vulgaris": {"sun": (6, 8, False)},
    "Allium schoenoprasum": {"sun": (3, 6, True)},
}


def extra_fields(entry):
    """(field values, sources keys to merge) for one ``EXTRA``-style entry."""
    sun_min, sun_ideal, sourced = entry["sun"]
    fields = {
        "sun_hours_min": sun_min,
        "sun_hours_ideal": sun_ideal,
        "afternoon_shade_helps": entry.get("shade", False),
        "toxic_people": entry.get("people", False),
        "toxic_pets": entry.get("pets", False),
        "toxicity_note": entry.get("note", ""),
        "allelopathy_radius_cm": entry.get("radius"),
        "allelopathy_sensitive": entry.get("sensitive", False),
        "keep_from_walls_cm": entry.get("walls"),
        "local_fit": entry.get("fit", ""),
        "local_tips": list(entry.get("tips", [])),
    }
    sources = {"sun_hours": list(SUN_SRC) if sourced else SUN_APPROX}
    if entry.get("sensitive"):
        sources["allelopathy"] = JUGLONE_SRC
    if entry.get("radius"):
        sources["allelopathy"] = entry["radius_src"]
    if entry.get("walls"):
        sources["walls"] = entry.get("walls_src", WALLS_SRC)
    if entry.get("people") or entry.get("pets") or entry.get("note"):
        sources["toxicity"] = entry.get(
            "toxicity_src", "Confianza media: verificar en la ficha de la ASPCA."
        )
    if entry.get("tips"):
        sources["local"] = list(entry.get("local_src", []))
    return fields, sources


# Field defaults, for the data migrations' reverse step.
EXTRA_DEFAULTS = {
    "sun_hours_min": None,
    "sun_hours_ideal": None,
    "afternoon_shade_helps": False,
    "toxic_people": False,
    "toxic_pets": False,
    "toxicity_note": "",
    "allelopathy_radius_cm": None,
    "allelopathy_sensitive": False,
    "keep_from_walls_cm": None,
    "local_fit": "",
    "local_tips": [],
}
EXTRA_SOURCE_KEYS = ("sun_hours", "allelopathy", "walls", "toxicity", "local")


# --- New species (migration 0007) --------------------------------------------
# Same compact format as seed_data.PLANTS plus "sources" (catalog URLs) and
# "v4" (an EXTRA-style entry). Sizes are a typical garden adult in Mendoza;
# where the research gives no verified figure the value is conservative and
# the roots/size note says "Aproximado" (``ROOTS_SRC``/``APPROX``).

WALNUT_REACH_SRC = (
    "Alcance: radio de copa + ~5 m (confianza media). La juglona del nogal negro está muy "
    "documentada (alta); la del nogal común (Juglans regia) también se midió en el suelo "
    f"(media). {SOURCES['uw_walnut']} {SOURCES['mdpi_walnut']} {SOURCES['ucmarin_walnut']}"
)


def _tree(name, name_en, g, sci, family, kind, height, spread, color, emoji, roots, src, v4, **kw):
    entry = {
        "name": name,
        "name_en": name_en,
        "g": g,
        "scientific_name": sci,
        "family": family,
        "kind": kind,
        "height": height,
        "spread_x": spread,
        "spread_y": spread,
        "spacing_cm": kw.pop("spacing_cm", spread),
        "sun": "full",
        "water": kw.pop("water", 5),
        "ph": kw.pop("ph", (6.0, 8.0)),
        "lifecycle": "tree",
        "rarity": kw.pop("rarity", 2),
        "color": color,
        "emoji": emoji,
        "flags": kw.pop("flags", {}),
        "roots": roots,
        "sources": [SOURCES[k] for k in src],
        "v4": v4,
    }
    entry.update(kw)
    return entry


PLANTS_V4 = [
    # --- Trees (S1) --------------------------------------------------------
    _tree(
        "Nogal",
        "Walnut",
        "m",
        "Juglans regia",
        "Juglandaceae",
        "harvest",
        1500,
        900,
        "#4F6B34",
        "🌳",
        ("pivotante", (150, 300), (500, 1000), True),
        ("ucmarin_walnut", "uw_walnut", "mdpi_walnut"),
        {"sun": (6, 8, False), "radius": 950, "radius_src": WALNUT_REACH_SRC},
        water=7,
        flags={"allelopathic": True},
        rarity=3,
    ),
    _tree(
        "Morera",
        "White mulberry",
        "f",
        "Morus alba",
        "Moraceae",
        "garden",
        1200,
        900,
        "#6FA03A",
        "🌳",
        ("fasciculada", (60, 150), (600, 1200), True),
        ("mza_plan", "losandes_mulberry", "ufifas_mulberry"),
        {"sun": (6, 8, False), "walls": 400},
        spacing_cm=800,
        rarity=1,
    ),
    _tree(
        "Fresno",
        "European ash",
        "m",
        "Fraxinus excelsior",
        "Oleaceae",
        "garden",
        1200,
        700,
        "#3F7A4E",
        "🌳",
        ("pivotante", (100, 250), (300, 600), True),
        ("mza_plan", "sandiego_trees"),
        {"sun": (6, 8, False), "walls": 300},
        rarity=1,
    ),
    _tree(
        "Plátano",
        "London plane",
        "m",
        "Platanus × hispanica",
        "Platanaceae",
        "garden",
        2000,
        1100,
        "#7C9A3E",
        "🌳",
        ("fasciculada", (60, 150), (500, 1000), True),
        ("sandiego_trees", "mza_plan"),
        {"sun": (6, 8, False), "walls": 500},
        spacing_cm=1000,
        rarity=1,
    ),
    _tree(
        "Olivo",
        "Olive",
        "m",
        "Olea europaea",
        "Oleaceae",
        "harvest",
        1000,
        800,
        "#8C9A6E",
        "🫒",
        ("fasciculada", (60, 150), (300, 800), True),
        ("sandiego_trees", "fao_salt"),
        {"sun": (8, 10, True)},
        water=2,
        ph=(6.5, 8.5),
        spacing_cm=600,
    ),
    _tree(
        "Jacarandá",
        "Jacaranda",
        "m",
        "Jacaranda mimosifolia",
        "Bignoniaceae",
        "garden",
        1200,
        1200,
        "#8A6FD0",
        "🌳",
        ("fasciculada", (60, 150), (500, 1000), True),
        ("ufifas_jacaranda", "sandiego_trees"),
        {"sun": (6, 8, False), "walls": 400},
        traits=["frostTender"],
        spacing_cm=1000,
    ),
    _tree(
        "Paraíso",
        "Chinaberry",
        "m",
        "Melia azedarach",
        "Meliaceae",
        "garden",
        1000,
        800,
        "#C9A93A",
        "🌳",
        ("pivotante", (100, 250), (300, 700), True),
        ("aspca_chinaberry", "ncstate_melia", "mza_plan"),
        {
            "sun": (6, 8, False),
            "people": True,
            "pets": True,
            "note": "Los frutos (bolitas amarillas) son tóxicos, y también la corteza y las hojas.",
            "toxicity_src": (
                f"Confianza alta: {SOURCES['aspca_chinaberry']} {SOURCES['ncstate_melia']}"
            ),
        },
        water=3,
        rarity=1,
    ),
    _tree(
        "Higuera",
        "Fig",
        "f",
        "Ficus carica",
        "Moraceae",
        "harvest",
        500,
        500,
        "#6E3E5E",
        "🌳",
        ("fasciculada", (100, 300), (300, 600), True),
        ("fao_salt",),
        {
            "sun": (6, 8, True),
            "walls": 300,
            # demo-v5 (S4): sap is a skin irritant with sun, not a poison
            # to eat, so no "tóxica" flag: the note alone says it.
            "note": (
                "La savia blanca de hojas y ramas irrita la piel con el sol: usá "
                "guantes y manga larga al podarla."
            ),
            "toxicity_src": f"Confianza alta: {SOURCES['ncstate_fig']}",
        },
        water=3,
        ph=(6.5, 8.5),
        spacing_cm=400,
    ),
    _tree(
        "Granado",
        "Pomegranate",
        "m",
        "Punica granatum",
        "Lythraceae",
        "harvest",
        400,
        300,
        "#C8322A",
        "🌳",
        ("fasciculada", (40, 120), (150, 300), True),
        ("fao_salt",),
        {"sun": (6, 8, True)},
        water=2,
        ph=(6.5, 8.5),
        spacing_cm=300,
    ),
    _tree(
        "Damasco",
        "Apricot",
        "m",
        "Prunus armeniaca",
        "Rosaceae",
        "harvest",
        500,
        500,
        "#E8913A",
        "🌳",
        ("fasciculada", (40, 120), (300, 500), True),
        ("fao_salt", "mapa_chlorosis"),
        {
            "sun": (8, 10, True),
            "note": KERNEL_NOTE,
            "toxicity_src": KERNEL_SRC,
        },
        traits=["frostTender"],
        spacing_cm=450,
    ),
    _tree(
        "Durazno",
        "Peach",
        "m",
        "Prunus persica",
        "Rosaceae",
        "harvest",
        450,
        450,
        "#E86A5A",
        "🍑",
        ("fasciculada", (40, 120), (300, 450), True),
        ("fao_salt", "mapa_chlorosis"),
        {
            "sun": (8, 10, True),
            "note": KERNEL_NOTE,
            "toxicity_src": KERNEL_SRC,
        },
        ph=(6.0, 7.5),
        traits=["frostTender"],
        spacing_cm=450,
    ),
    _tree(
        "Ciruelo",
        "Plum",
        "m",
        "Prunus domestica",
        "Rosaceae",
        "harvest",
        500,
        450,
        "#5A3A6E",
        "🌳",
        ("fasciculada", (40, 120), (300, 450), True),
        ("fao_salt",),
        {
            "sun": (6, 8, False),
            "note": KERNEL_NOTE,
            "toxicity_src": KERNEL_SRC,
        },
        traits=["frostTender"],
        spacing_cm=450,
    ),
    _tree(
        "Membrillo",
        "Quince",
        "m",
        "Cydonia oblonga",
        "Rosaceae",
        "harvest",
        450,
        400,
        "#D8B83A",
        "🌳",
        ("fasciculada", (40, 120), (250, 400), True),
        ("mapa_chlorosis",),
        {"sun": (6, 8, False)},
        traits=["frostTender"],
        spacing_cm=400,
    ),
    # --- Vegetables, fruit and a vine (S4, S8) -------------------------------
    {
        "name": "Papa",
        "name_en": "Potato",
        "g": "f",
        "scientific_name": "Solanum tuberosum",
        "family": "Solanaceae",
        "kind": "harvest",
        "height": 60,
        "spread_x": 50,
        "spread_y": 50,
        "spacing_cm": 30,
        "sun": "full",
        "water": 5,
        "ph": (5.5, 7.0),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#C9A46A",
        "emoji": "🥔",
        "flags": {},
        "traits": ["frostTender"],
        "roots": ("tuberosa", (30, 60), (30, 60), True),
        "sources": [SOURCES["uc_placer"], SOURCES["fao_salt"]],
        "v4": {
            "sun": (6, 8, True),
            "note": "Las hojas, los tallos y las papas verdes caen mal si se comen.",
            "sensitive": True,
        },
    },
    {
        "name": "Espinaca",
        "name_en": "Spinach",
        "g": "f",
        "scientific_name": "Spinacia oleracea",
        "family": "Amaranthaceae",
        "kind": "harvest",
        "height": 25,
        "spread_x": 15,
        "spread_y": 15,
        "spacing_cm": 15,
        "sun": "partial",
        "water": 5,
        "ph": (6.0, 7.5),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#2F6B3A",
        "emoji": "🥬",
        "flags": {},
        "traits": ["heatBolt"],
        "roots": ("fasciculada", (15, 30), (15, 25), True),
        "sources": [SOURCES["uc_placer"], SOURCES["iowa_shade"], SOURCES["fao_salt"]],
        "v4": {"sun": (2, 5, True), "shade": True},
    },
    {
        "name": "Rúcula",
        "name_en": "Arugula",
        "g": "f",
        "scientific_name": "Eruca vesicaria",
        "family": "Brassicaceae",
        "kind": "harvest",
        "height": 30,
        "spread_x": 12,
        "spread_y": 12,
        "spacing_cm": 10,
        "sun": "partial",
        "water": 5,
        "ph": (6.0, 7.5),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#5E9A3A",
        "emoji": "🥬",
        "flags": {},
        "traits": ["heatBolt"],
        "roots": ("pivotante", (15, 30), (10, 20), True),
        "sources": [SOURCES["uc_placer"], SOURCES["iowa_shade"]],
        "v4": {"sun": (3, 6, True), "shade": True},
    },
    {
        "name": "Rabanito",
        "name_en": "Radish",
        "g": "m",
        "scientific_name": "Raphanus sativus",
        "family": "Brassicaceae",
        "kind": "harvest",
        "height": 20,
        "spread_x": 60,
        "spread_y": 10,
        "spacing_cm": 5,
        "sun": "partial",
        "water": 5,
        "ph": (6.0, 7.5),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#D0457A",
        "emoji": "🌱",
        "flags": {},
        "days": (25, 35),
        "default_count": 12,
        "roots": ("pivotante", (10, 20), (5, 10), True),
        "sources": [SOURCES["uc_placer"]],
        "v4": {"sun": (4, 6, True)},
    },
    {
        "name": "Remolacha",
        "name_en": "Beetroot",
        "g": "f",
        "scientific_name": "Beta vulgaris",
        "family": "Amaranthaceae",
        "kind": "harvest",
        "height": 35,
        "spread_x": 80,
        "spread_y": 20,
        "spacing_cm": 10,
        "sun": "partial",
        "water": 5,
        "ph": (6.0, 8.0),
        "lifecycle": "biennial",
        "rarity": 1,
        "color": "#8E2A4A",
        "emoji": "🌱",
        "flags": {},
        "default_count": 8,
        "roots": ("pivotante", (20, 40), (10, 20), True),
        "sources": [SOURCES["uc_placer"], SOURCES["fao_salt"]],
        "v4": {"sun": (4, 6, True)},
    },
    {
        "name": "Arveja",
        "name_en": "Pea",
        "g": "f",
        "scientific_name": "Pisum sativum",
        "family": "Fabaceae",
        "kind": "harvest",
        "height": 120,
        "spread_x": 100,
        "spread_y": 20,
        "spacing_cm": 5,
        "sun": "partial",
        "water": 5,
        "ph": (6.0, 7.5),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#6FAF5A",
        "emoji": "🫛",
        "flags": {},
        "default_count": 20,
        "roots": ("pivotante", (40, 80), (20, 40), True),
        "sources": [SOURCES["uc_placer"], SOURCES["iowa_shade"]],
        "v4": {"sun": (4, 6, True)},
    },
    {
        "name": "Ajo",
        "name_en": "Garlic",
        "g": "m",
        "scientific_name": "Allium sativum",
        "family": "Amaryllidaceae",
        "kind": "harvest",
        "height": 50,
        "spread_x": 15,
        "spread_y": 15,
        "spacing_cm": 12,
        "sun": "full",
        "water": 3,
        "ph": (6.0, 8.0),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#E8E0CC",
        "emoji": "🧄",
        "flags": {},
        "sow_south": [3, 4, 5],
        "roots": ("bulbo", (20, 40), (10, 20), True),
        "sources": [SOURCES["uc_placer"]],
        "v4": {"sun": (6, 8, True)},
    },
    {
        "name": "Pepino",
        "name_en": "Cucumber",
        "g": "m",
        "scientific_name": "Cucumis sativus",
        "family": "Cucurbitaceae",
        "kind": "harvest",
        "height": 40,
        "spread_x": 120,
        "spread_y": 60,
        "spacing_cm": 50,
        "sun": "full",
        "water": 7,
        "ph": (6.0, 7.5),
        "lifecycle": "annual",
        "rarity": 1,
        "color": "#3E8A3A",
        "emoji": "🥒",
        "flags": {"pollinator": True},
        "traits": ["frostTender"],
        "roots": ("fasciculada", (40, 80), (60, 120), True),
        "sources": [SOURCES["uc_placer"], SOURCES["fao_salt"]],
        "v4": {"sun": (6, 8, True)},
    },
    {
        "name": "Arándano",
        "name_en": "Blueberry",
        "g": "m",
        "scientific_name": "Vaccinium corymbosum",
        "family": "Ericaceae",
        "kind": "harvest",
        "height": 150,
        "spread_x": 120,
        "spread_y": 120,
        "spacing_cm": 120,
        "sun": "full",
        "water": 7,
        "ph": (4.5, 5.5),
        "lifecycle": "shrub",
        "rarity": 3,
        "color": "#4A5AA8",
        "emoji": "🫐",
        "flags": {"pollinator": True},
        "roots": ("fasciculada", (20, 40), (40, 80), True),
        "sources": [SOURCES["osu_acid"]],
        "v4": {
            "sun": (6, 8, True),
            "sensitive": True,
            "fit": "conditions",
            "tips": [
                ACID_POT_TIP.format(name="el arándano", ph="4,5 a 5,5"),
                SULFUR_TIP,
                "Riego seguido con agua de red: sus raíces son finas y superficiales.",
            ],
            "local_src": [SOURCES["osu_acid"]],
        },
    },
    {
        "name": "Vid",
        "name_en": "Grapevine",
        "g": "f",
        "scientific_name": "Vitis vinifera",
        "family": "Vitaceae",
        "kind": "harvest",
        "height": 250,
        "spread_x": 300,
        "spread_y": 100,
        "spacing_cm": 250,
        "sun": "full",
        "water": 5,
        "ph": (6.0, 8.5),
        "lifecycle": "climber",
        "rarity": 1,
        "color": "#6A3A7A",
        "emoji": "🍇",
        "flags": {},
        "roots": ("pivotante", (100, 300), (200, 400), True),
        "sources": [SOURCES["fao_salt"]],
        "v4": {"sun": (8, 10, True)},
    },
]


def plant_kwargs_v4(entry):
    """Model field values for a ``PLANTS_V4`` entry: the compact catalog
    fields, its own catalog sources and the demo-v4 values."""
    from apps.catalog.seed_data import ROOTS_SRC, plant_kwargs

    kw = plant_kwargs(entry)
    fields, sources = extra_fields(entry["v4"])
    kw.update(fields)
    kw["sources"] = {"catalog": list(entry["sources"]), **sources}
    if entry["roots"][3]:
        kw["sources"]["roots"] = ROOTS_SRC
    return kw
