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
    "Erythrina crista-galli": {"sun": (6, 8, False)},
    "Gleditsia triacanthos": {"sun": (6, 8, False)},
    "Robinia pseudoacacia": {"sun": (6, 8, False)},
    "Solanum lycopersicum": {
        "sun": (6, 8, True),
        "pets": True,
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
        "pets": True,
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
    if entry.get("people") or entry.get("pets"):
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
