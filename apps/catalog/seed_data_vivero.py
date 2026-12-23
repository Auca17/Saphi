"""Second nursery round: the plants photographed on the shelves of a Mendoza
garden centre (December 2026).

Same entry format as ``PLANTS_V4``, one row per plant. Sizes, watering, pH
and toxicity follow the sources named in each row; plants sold here for
indoors carry the size they reach at home, not in the wild. Only plants whose
label or shape was certain are here: ``docs/plants-sources.md`` lists the
photos left out and why.
"""

from apps.catalog.seed_data_v4 import ACID_POT_TIP, plant_kwargs_v4

_NC = "https://plants.ces.ncsu.edu/plants/"
_ASPCA = "https://www.aspca.org/pet-care/aspca-poison-control/toxic-and-non-toxic-plants/"
_RHS = "https://www.rhs.org.uk/plants/"
_UF = "https://edis.ifas.ufl.edu/publication/"
_WIKI = "https://en.wikipedia.org/wiki/"

# --- Tips ------------------------------------------------------------------------

UNDER_ROOF_TIP = "No aguanta las heladas: de mayo a septiembre va bajo techo."
BRIGHT_ROOM_TIP = "Ponela cerca de una ventana con mucha luz, sin sol fuerte del mediodía."
BRIGHT_ROOM_TIP_M = "Ponelo cerca de una ventana con mucha luz, sin sol fuerte del mediodía."
NOON_SHADE_TIP = "Dale sombra al mediodía en verano."
FROST_TIP = "Las heladas fuertes la queman: el primer invierno, tapala de noche."

# --- Toxicity notes shared by several plants ----------------------------------------

_BEGONIA = "La raíz es la parte más tóxica. Cuidado con perros y gatos que muerden o escarban."
_MALVON = "Las hojas caen mal a perros y gatos si comen varias."
_FICUS = "La savia blanca irrita la piel, y las hojas caen mal a perros y gatos."
_AROID = "Las hojas queman la boca si se muerden, a personas, perros y gatos."


def _toxic(level, *urls):
    return f"Confianza {level}: " + " ".join(urls)


def _row(
    name, name_en, g, sci, family, size, water, ph, color, emoji, roots, sources, *, sun="full",
    hours=(5, 6), cycle="perennial", tender=False, shade=False, people=False, pets=False,
    note="", tox=("media",), tips=(), local=None, indoor=False, spacing=None, **flags,
):  # fmt: skip
    """One plant. ``size`` is (height, spread) in cm; ``roots`` is (type,
    depth range, spread range); ``tox`` is (confidence, extra sources)."""
    height, spread = size
    v4 = {"sun": (*hours, False), "shade": shade}
    if note:
        level, *extra = tox
        v4 |= {"people": people, "pets": pets, "note": note}
        v4["toxicity_src"] = _toxic(level, *(extra or sources[:1]))
    if tips:
        v4 |= {"tips": list(tips), "local_src": list(local or sources[:1])}
    if indoor:
        v4["fit"] = "conditions"
    return {
        "name": name,
        "name_en": name_en,
        "g": g,
        "scientific_name": sci,
        "family": family,
        "kind": "garden",
        "height": height,
        "spread_x": spread,
        "spread_y": spread,
        "spacing_cm": spacing or spread,
        "sun": sun,
        "water": water,
        "ph": ph,
        "lifecycle": cycle,
        "rarity": 1,
        "color": color,
        "emoji": emoji,
        "traits": ["frostTender"] if tender or indoor else [],
        "flags": flags,
        "roots": (*roots, True),
        "sources": list(sources),
        "v4": v4,
    }


_PART = {"sun": "partial", "hours": (2, 4)}
_ROOM = {"sun": "partial", "hours": (1, 3), "indoor": True}

PLANTS_VIVERO = [
    # --- Shrubs -----------------------------------------------------------------------
    _row("Rhus crenata", "Dune crow-berry", "f", "Searsia crenata", "Anacardiaceae", (250, 250), 3, (6.0, 8.0), "#7F9C3A", "🌿", ("fasciculada", (50, 100), (100, 200)), ("https://pza.sanbi.org/node/10931",), cycle="shrub", spacing=100, tips=(FROST_TIP,)),
    _row("Coprosma", "Mirror bush", "f", "Coprosma repens", "Rubiaceae", (150, 120), 4, (6.0, 8.0), "#8A5548", "🌿", ("fasciculada", (30, 60), (60, 120)), ("https://www.nzpcn.org.nz/flora_details.aspx?ID=1730", _WIKI + "Coprosma_repens"), cycle="shrub", tender=True, hours=(4, 6)),
    _row("Hypericum", "St John's wort", "m", "Hypericum calycinum", "Hypericaceae", (40, 60), 4, (5.5, 7.0), "#D8B02C", "🌼", ("rizoma", (20, 40), (50, 100)), (_NC + "hypericum-calycinum/",), cycle="shrub", hours=(4, 6), people=True, pets=True, note="Las hojas y la savia son tóxicas si se comen, e irritan la piel.", tox=("alta", _NC + "hypericum-calycinum/", _ASPCA + "st-johns-wort"), invasive=True, pollinator=True),
    _row("Laurel de flor", "Oleander", "m", "Nerium oleander", "Apocynaceae", (300, 200), 3, (6.0, 8.2), "#D66A8E", "🌸", ("fasciculada", (60, 120), (120, 250)), (_NC + "nerium-oleander/",), cycle="shrub", hours=(6, 8), people=True, pets=True, note="Todas sus partes son muy tóxicas si se comen, incluso secas: puede ser mortal. No quemes las ramas.", tox=("alta", _NC + "nerium-oleander/", _ASPCA + "oleander")),
    _row("Azarero", "Japanese pittosporum", "m", "Pittosporum tobira", "Pittosporaceae", (250, 180), 4, (5.5, 8.2), "#3F8A54", "🌿", ("fasciculada", (40, 90), (80, 180)), (_NC + "pittosporum-tobira/",), cycle="shrub", hours=(4, 6), spacing=120, pollinator=True),
    _row("Jazmín del cabo", "Gardenia", "m", "Gardenia jasminoides", "Rubiaceae", (120, 100), 6, (5.0, 6.0), "#DDD6BE", "🤍", ("fasciculada", (25, 50), (50, 100)), (_NC + "gardenia-jasminoides/",), cycle="shrub", **_PART, shade=True, pets=True, note="Las hojas y los frutos caen mal a perros y gatos.", tox=("alta", _ASPCA + "gardenia"), tips=(ACID_POT_TIP.format(name="el jazmín del cabo", ph="5 a 6"), NOON_SHADE_TIP)),
    _row("Verónica", "Showy hebe", "f", "Hebe speciosa", "Plantaginaceae", (120, 120), 5, (6.6, 8.0), "#6E4FA8", "💜", ("fasciculada", (25, 50), (60, 120)), (_RHS + "105261/hebe-speciosa/details",), cycle="shrub", tender=True, hours=(4, 6), pollinator=True),
    _row("Euryops", "African bush daisy", "m", "Euryops chrysanthemoides", "Asteraceae", (90, 100), 4, (6.0, 7.8), "#E0B62C", "🌼", ("fasciculada", (30, 60), (50, 100)), (_UF + "FP220",), cycle="shrub", tender=True, hours=(5, 7), pollinator=True),
    _row("Buddleia amarilla", "Madagascar butterfly bush", "f", "Buddleja madagascariensis", "Scrophulariaceae", (300, 300), 4, (6.0, 8.0), "#DE9A34", "🧡", ("fasciculada", (50, 100), (120, 250)), (_RHS + "28087/buddleja-madagascariensis/details",), cycle="shrub", tender=True, hours=(5, 7), pollinator=True),
    _row("Estrella federal", "Poinsettia", "f", "Euphorbia pulcherrima", "Euphorbiaceae", (150, 120), 5, (5.8, 7.0), "#C8322E", "❤️", ("fasciculada", (30, 60), (60, 120)), (_NC + "euphorbia-pulcherrima/",), cycle="shrub", tender=True, hours=(4, 6), people=True, pets=True, note="La savia blanca irrita la piel y los ojos, y cae mal si se come. Es toxicidad leve.", tox=("alta", _NC + "euphorbia-pulcherrima/", _ASPCA + "poinsettia"), tips=(UNDER_ROOF_TIP,)),
    _row("Salvia greggii", "Autumn sage", "f", "Salvia greggii", "Lamiaceae", (75, 75), 3, (6.0, 8.0), "#C93A6E", "🌸", ("fasciculada", (40, 70), (50, 90)), (_NC + "salvia-greggii/",), cycle="shrub", hours=(6, 8), pollinator=True),
    # --- Leafy perennials and season flowers ----------------------------------------------
    _row("Salvia guaranítica", "Anise-scented sage", "f", "Salvia guaranitica", "Lamiaceae", (120, 100), 5, (6.0, 7.8), "#2F4FB0", "💙", ("tuberosa", (25, 50), (50, 100)), (_NC + "salvia-guaranitica/",), hours=(4, 6), native=True, pollinator=True),
    _row("Coral", "Scarlet sage", "m", "Salvia splendens", "Lamiaceae", (45, 25), 6, (6.0, 7.5), "#D2322C", "❤️", ("fasciculada", (15, 30), (20, 35)), (_NC + "salvia-splendens/",), cycle="annual", tender=True, hours=(4, 6), pollinator=True),
    _row("Verbena bonariensis", "Purpletop vervain", "f", "Verbena bonariensis", "Verbenaceae", (120, 60), 3, (5.5, 8.0), "#8A5CB0", "💜", ("fasciculada", (25, 50), (30, 60)), (_NC + "verbena-bonariensis/",), hours=(6, 8), spacing=45, native=True, pollinator=True),
    _row("Achillea", "Yarrow", "f", "Achillea millefolium", "Asteraceae", (70, 60), 3, (6.0, 8.0), "#CDB9A0", "🤍", ("rizoma", (20, 40), (50, 100)), (_NC + "achillea-millefolium/",), hours=(6, 8), spacing=45, people=True, pets=True, note="Tocarla mucho puede irritar la piel, y cae mal a perros y gatos si la comen.", tox=("alta", _ASPCA + "yarrow", _NC + "achillea-millefolium/"), invasive=True, pollinator=True),
    _row("Aster", "New York aster", "m", "Symphyotrichum novi-belgii", "Asteraceae", (100, 50), 5, (5.5, 7.5), "#7B72C4", "💜", ("rizoma", (20, 40), (40, 70)), (_NC + "symphyotrichum-novi-belgii/",), hours=(6, 8), pollinator=True),
    _row("Siempreviva", "Strawflower", "f", "Xerochrysum bracteatum", "Asteraceae", (60, 35), 4, (5.5, 7.8), "#C24A84", "🌸", ("fasciculada", (20, 40), (25, 45)), (_NC + "xerochrysum-bracteatum/",), cycle="annual", hours=(6, 8), pollinator=True),
    _row("Tagete", "French marigold", "m", "Tagetes patula", "Asteraceae", (25, 25), 4, (6.0, 7.8), "#E0852A", "🧡", ("fasciculada", (15, 30), (20, 35)), (_NC + "tagetes-patula/",), cycle="annual", tender=True, hours=(6, 8), note="Si te cae savia en la piel lastimada y le da el sol, puede irritar.", pollinator=True),
    _row("Cretona", "Coleus", "f", "Coleus scutellarioides", "Lamiaceae", (50, 45), 6, (6.0, 7.2), "#7A2F48", "🍂", ("fasciculada", (15, 30), (25, 45)), (_NC + "coleus-scutellarioides/",), cycle="annual", tender=True, **_PART, shade=True, people=True, pets=True, note="Cae mal a perros y gatos, y tocarla seguido puede irritar la piel.", tox=("alta", _ASPCA + "coleus", _NC + "coleus-scutellarioides/")),
    _row("Iresine", "Bloodleaf", "f", "Iresine herbstii", "Amaranthaceae", (40, 50), 6, (6.0, 7.5), "#A8B84C", "🍃", ("fasciculada", (15, 30), (25, 45)), (_NC + "iresine-herbstii/", _ASPCA + "bloodleaf"), tender=True, hours=(3, 5), sun="partial", shade=True),
    _row("Alegría Nueva Guinea", "New Guinea impatiens", "f", "Impatiens hawkeri", "Balsaminaceae", (40, 45), 7, (5.8, 7.0), "#E2707C", "🌸", ("fasciculada", (12, 25), (25, 45)), (_NC + "impatiens-hawkeri/",), cycle="annual", tender=True, **_PART, shade=True),
    _row("Begonia Big", "Big begonia", "f", "Begonia × benariensis", "Begoniaceae", (45, 40), 5, (5.8, 7.0), "#E0607A", "🌸", ("fasciculada", (15, 30), (25, 45)), (_NC + "begonia-x-benaratensis-big-group/", _NC + "begonia/"), cycle="annual", tender=True, hours=(3, 5), sun="partial", shade=True, people=True, pets=True, note=_BEGONIA, tox=("alta", _ASPCA + "begonia", _NC + "begonia/")),
    _row("Begonia azúcar", "Wax begonia", "f", "Begonia × semperflorens-cultorum", "Begoniaceae", (25, 25), 5, (5.8, 7.0), "#C23A3E", "🌺", ("fasciculada", (10, 20), (15, 30)), (_NC + "begonia-wax-types/",), cycle="annual", tender=True, hours=(3, 5), sun="partial", shade=True, people=True, pets=True, note=_BEGONIA, tox=("alta", _ASPCA + "begonia", _NC + "begonia-wax-types/")),
    _row("Malvón", "Zonal geranium", "m", "Pelargonium × hortorum", "Geraniaceae", (50, 45), 4, (6.0, 7.5), "#D23B34", "🌺", ("fasciculada", (20, 40), (30, 50)), (_NC + "pelargonium-x-hybridum/",), tender=True, hours=(5, 7), pets=True, note=_MALVON, tox=("alta", _ASPCA + "geranium")),
    _row("Stachys", "Lamb's ear", "m", "Stachys byzantina", "Lamiaceae", (40, 45), 3, (5.5, 8.0), "#A9B8A2", "🤍", ("rizoma", (12, 25), (30, 60)), (_NC + "stachys-byzantina/",), hours=(5, 7), pollinator=True),
    _row("Senecio", "Dusty miller", "m", "Jacobaea maritima", "Asteraceae", (40, 30), 3, (5.5, 7.5), "#B4C3C6", "🌿", ("fasciculada", (20, 35), (25, 40)), (_NC + "jacobaea-maritima/", _RHS + "353574/jacobaea-maritima/details"), hours=(5, 7), people=True, pets=True, note="Todas sus partes son tóxicas si se comen: pueden dañar el hígado, también a perros y gatos.", tox=("alta", _NC + "jacobaea-maritima/"), pollinator=True),
    _row("Clavel", "Carnation", "m", "Dianthus caryophyllus", "Caryophyllaceae", (50, 25), 4, (6.5, 8.0), "#C4344A", "🌺", ("fasciculada", (20, 35), (20, 35)), (_NC + "dianthus-caryophyllus/",), hours=(5, 7), pets=True, note="Cae mal a perros y gatos si lo comen. Es toxicidad leve.", tox=("alta", _ASPCA + "carnation"), pollinator=True),
    _row("Alyssum", "Sweet alyssum", "m", "Lobularia maritima", "Brassicaceae", (15, 25), 4, (5.5, 8.0), "#D8D8D0", "🤍", ("fasciculada", (10, 20), (15, 30)), (_NC + "lobularia-maritima/", _ASPCA + "alyssum"), cycle="annual", hours=(4, 6), pollinator=True),
    _row("Gazania", "Treasure flower", "f", "Gazania rigens", "Asteraceae", (25, 25), 3, (6.0, 7.8), "#E39A2C", "🌼", ("fasciculada", (15, 30), (20, 35)), (_NC + "gazania-rigens/",), tender=True, hours=(6, 8), pollinator=True),
    _row("Arctotis", "African daisy", "f", "Arctotis × hybrida", "Asteraceae", (40, 30), 3, (6.0, 7.8), "#C75A3C", "🌼", ("fasciculada", (15, 30), (20, 40)), (_NC + "arctotis/",), tender=True, hours=(6, 8), pollinator=True),
    _row("Dimorfoteca", "Cape marigold", "f", "Dimorphotheca ecklonis", "Asteraceae", (60, 60), 3, (6.0, 8.0), "#B9A6CE", "🌼", ("fasciculada", (20, 40), (40, 70)), (_RHS + "46928/details", _ASPCA + "cape-marigold"), tender=True, hours=(6, 8), pollinator=True),
    _row("Ajuga", "Bugleweed", "f", "Ajuga reptans", "Lamiaceae", (20, 30), 6, (5.5, 7.0), "#5A4E86", "💙", ("rizoma", (8, 20), (30, 60)), (_NC + "ajuga-reptans/",), **_PART, shade=True, invasive=True, pollinator=True),
    _row("Boina de vasco", "Leopard plant", "f", "Farfugium japonicum", "Asteraceae", (50, 50), 7, (5.8, 7.2), "#3E7A48", "🍃", ("rizoma", (20, 40), (35, 60)), (_NC + "farfugium-japonicum/",), sun="shade", hours=(1, 3), shade=True),
    _row("Mimosa", "Sensitive plant", "f", "Mimosa pudica", "Fabaceae", (45, 60), 5, (6.0, 7.5), "#C77BB4", "🌸", ("pivotante", (20, 40), (25, 45)), (_WIKI + "Mimosa_pudica",), cycle="annual", tender=True, hours=(4, 6), pets=True, note="Tiene mimosina, que cae mal a los animales si la comen."),
    _row("Asparagus", "Asparagus fern", "m", "Asparagus aethiopicus", "Asparagaceae", (60, 100), 4, (6.0, 7.5), "#7DB04C", "🌿", ("tuberosa", (20, 40), (40, 70)), (_NC + "asparagus-densiflorus-sprengeri-group/",), tender=True, **_PART, shade=True, people=True, pets=True, note="Las bolitas rojas caen mal si se comen, y tocarlo mucho irrita la piel.", tox=("alta", _ASPCA + "asparagus-fern", _NC + "asparagus-densiflorus-sprengeri-group/")),
    _row("Lazo de amor", "Spider plant", "m", "Chlorophytum comosum", "Asparagaceae", (40, 45), 5, (6.0, 8.0), "#9CC07A", "🍃", ("tuberosa", (12, 25), (20, 35)), (_NC + "chlorophytum-comosum/", _ASPCA + "spider-plant"), tender=True, **_PART, shade=True, tips=(UNDER_ROOF_TIP,)),
    _row("Zephyranthes", "White rain lily", "f", "Zephyranthes candida", "Amaryllidaceae", (25, 10), 5, (5.5, 8.0), "#C9D6C2", "🤍", ("bulbo", (8, 15), (8, 15)), (_NC + "zephyranthes-candida/", _WIKI + "Zephyranthes_candida"), hours=(4, 6), people=True, pets=True, note="El bulbo es tóxico si se come. Cuidado con perros que escarban.", tox=("media", _WIKI + "Zephyranthes_candida"), native=True, pollinator=True),
    _row("Orquídea Cymbidium", "Cymbidium orchid", "f", "Cymbidium sp.", "Orchidaceae", (70, 50), 6, (5.5, 6.5), "#D29AAE", "🌸", ("fasciculada", (12, 25), (15, 30)), (_NC + "cymbidium/",), **_PART, indoor=True, shade=True, tips=("Va en maceta con corteza de pino, nunca en la tierra del jardín.", UNDER_ROOF_TIP)),
    _row("Beschorneria", "Mexican lily", "f", "Beschorneria yuccoides", "Asparagaceae", (150, 100), 2, (6.0, 8.0), "#7E9C94", "🌵", ("fasciculada", (30, 60), (60, 110)), (_NC + "beschorneria-yuccoides/",), hours=(5, 7), tips=("Aguanta hasta unos 5 grados bajo cero: en zonas más frías, ponela contra una pared al norte.",)),
    # --- Creepers and climbers ----------------------------------------------------------------
    _row("Petunia", "Petunia", "f", "Petunia × hybrida", "Solanaceae", (30, 50), 6, (6.0, 7.5), "#B0346E", "🌸", ("fasciculada", (15, 30), (25, 45)), (_NC + "petunia-x-hybrida/", _ASPCA + "petunia"), cycle="annual", tender=True, hours=(5, 7), spacing=30, pollinator=True),
    _row("Lantana rastrera", "Trailing lantana", "f", "Lantana montevidensis", "Verbenaceae", (40, 120), 3, (6.0, 7.8), "#A46AC0", "💜", ("fasciculada", (30, 60), (80, 150)), (_NC + "lantana-montevidensis/",), cycle="shrub", tender=True, hours=(6, 8), people=True, pets=True, note="Las hojas y las bolitas son tóxicas si se comen, y las hojas irritan la piel.", tox=("alta", _NC + "lantana-montevidensis/", _ASPCA + "lantana"), native=True, pollinator=True),
    _row("Tiki tiki", "Frogfruit", "f", "Phyla nodiflora", "Verbenaceae", (10, 50), 3, (6.0, 8.2), "#A8B896", "🌿", ("fasciculada", (10, 25), (40, 80)), (_NC + "phyla-nodiflora/",), hours=(4, 6), spacing=30, native=True, invasive=True, pollinator=True),
    _row("Oxalis", "Purple shamrock", "m", "Oxalis triangularis", "Oxalidaceae", (25, 40), 5, (5.5, 7.5), "#6E3B52", "🍀", ("rizoma", (10, 20), (20, 40)), (_NC + "oxalis-triangularis/common-name/false-shamrock/", _RHS + "50979/oxalis-triangularis/details"), hours=(3, 5), sun="partial", shade=True, people=True, pets=True, note="Las hojas caen mal si se comen, sobre todo a perros y gatos. Es toxicidad leve.", tox=("alta", _NC + "oxalis-triangularis/common-name/false-shamrock/"), tips=("De noche y con poca luz cierra las hojas: es normal.",)),
    _row("Licopodio", "African clubmoss", "m", "Selaginella kraussiana", "Selaginellaceae", (8, 40), 8, (5.5, 7.2), "#7DBB45", "🌿", ("fasciculada", (5, 12), (20, 40)), (_NC + "selaginella-kraussiana/",), indoor=True, sun="shade", hours=(1, 2), shade=True, spacing=25, tips=("El sol directo y el aire seco lo queman: va a la sombra y con la tierra siempre húmeda.", UNDER_ROOF_TIP)),
    _row("Dichondra", "Kidney weed", "f", "Dichondra repens", "Convolvulaceae", (8, 40), 5, (6.0, 7.8), "#4F9A4A", "🍀", ("fasciculada", (5, 15), (30, 60)), ("https://ipm.ucanr.edu/TOOLS/TURF/TURFSPECIES/dichondra.html",), hours=(3, 6), spacing=20, invasive=True),
    _row("Hiedra", "English ivy", "f", "Hedera helix", "Araliaceae", (300, 200), 4, (5.5, 8.2), "#2F6E46", "🍃", ("fasciculada", (30, 60), (80, 150)), (_NC + "hedera-helix/",), cycle="climber", **_PART, spacing=60, people=True, pets=True, note="Las hojas y los frutos son tóxicos si se comen, y la savia irrita la piel: podala con guantes.", tox=("alta", _ASPCA + "english-ivy", _NC + "hedera-helix/"), invasive=True),
    _row("Geranio hiedra", "Ivy geranium", "m", "Pelargonium peltatum", "Geraniaceae", (35, 60), 4, (6.0, 7.5), "#D86AA0", "🌸", ("fasciculada", (15, 35), (25, 50)), (_NC + "pelargonium-peltatum/",), tender=True, hours=(4, 6), pets=True, note=_MALVON, tox=("alta", _NC + "pelargonium-peltatum/", _ASPCA + "geranium")),
    _row("Ipomoea", "Ornamental sweet potato", "f", "Ipomoea batatas", "Convolvulaceae", (30, 150), 5, (5.8, 7.5), "#B7CC3A", "🍃", ("tuberosa", (20, 40), (40, 80)), (_NC + "ipomoea-batatas/", _ASPCA + "sweet-potato-vine"), cycle="annual", tender=True, hours=(4, 6), spacing=60),
    _row("Potus", "Golden pothos", "m", "Epipremnum aureum", "Araceae", (40, 100), 4, (6.0, 7.5), "#6FA83E", "🍃", ("fasciculada", (12, 25), (20, 40)), (_NC + "epipremnum-aureum/",), cycle="climber", **_ROOM, people=True, pets=True, note=_AROID, tox=("alta", _ASPCA + "golden-pothos", _NC + "epipremnum-aureum/"), tips=(BRIGHT_ROOM_TIP_M, UNDER_ROOF_TIP)),
    # --- Succulents -----------------------------------------------------------------------------
    _row("Aloe vera", "Aloe vera", "m", "Aloe vera", "Asphodelaceae", (50, 50), 2, (6.0, 8.0), "#7FA878", "🌵", ("fasciculada", (12, 25), (30, 50)), (_NC + "aloe-vera/",), indoor=True, hours=(4, 6), people=True, pets=True, note="El jugo amarillo de la hoja irrita la piel y cae mal si se come, a personas y mascotas.", tox=("alta", _ASPCA + "aloe", _NC + "aloe-vera/"), tips=(UNDER_ROOF_TIP,)),
    _row("Sansevieria", "Snake plant", "f", "Dracaena trifasciata", "Asparagaceae", (80, 35), 2, (6.0, 8.0), "#5E8A5A", "🪴", ("rizoma", (12, 25), (20, 35)), (_NC + "dracaena-trifasciata/",), **_ROOM, people=True, pets=True, note="Las hojas caen mal si se comen, a personas, perros y gatos.", tox=("alta", _ASPCA + "snake-plant", _NC + "dracaena-trifasciata/"), tips=(BRIGHT_ROOM_TIP, UNDER_ROOF_TIP)),
    _row("Kalanchoe", "Florist's kalanchoe", "m", "Kalanchoe blossfeldiana", "Crassulaceae", (30, 25), 3, (6.0, 7.5), "#E0582E", "🧡", ("fasciculada", (10, 20), (15, 25)), (_NC + "kalanchoe-blossfeldiana/",), **_PART, indoor=True, people=True, pets=True, note="Las hojas y las flores son tóxicas si se comen: pueden alterar el corazón.", tox=("alta", _ASPCA + "kalanchoe", _NC + "kalanchoe-blossfeldiana/"), tips=(UNDER_ROOF_TIP,)),
    _row("Euforbia", "Cow's horn cactus", "f", "Euphorbia grandicornis", "Euphorbiaceae", (120, 80), 2, (6.0, 7.8), "#5E9A44", "🌵", ("fasciculada", (20, 40), (30, 60)), ("https://nparks.gov.sg/florafaunaweb/flora/6/3/6332", _WIKI + "Euphorbia_grandicornis"), indoor=True, hours=(4, 6), people=True, pets=True, note="La savia blanca quema la piel y los ojos, y es tóxica si se come. Usá guantes.", tox=("media", _NC + "euphorbia/"), tips=(UNDER_ROOF_TIP,)),
    _row("As de basto", "Candle plant", "m", "Curio articulatus", "Asteraceae", (40, 30), 2, (6.0, 7.8), "#7FA394", "🌵", ("tuberosa", (10, 25), (20, 40)), (_RHS + "353572/curio-articulatus/details", _WIKI + "Curio_articulatus"), indoor=True, hours=(4, 6), people=True, pets=True, note="Las plantas de este género son tóxicas si se comen, para personas y mascotas.", tox=("media", "https://worldofsucculents.com/curio-articulatus-candle-plant/"), tips=(UNDER_ROOF_TIP, "En verano descansa y pierde las hojas: es normal, regalo menos.")),
    _row("Manto de la Virgen", "Rosea ice plant", "m", "Drosanthemum floribundum", "Aizoaceae", (15, 60), 2, (6.0, 7.8), "#D77FC0", "🌸", ("fasciculada", (10, 20), (30, 60)), ("https://www.airedesantafe.com.ar/estilo-vida/donde-ubicar-el-manto-la-virgen-que-crezca-cascada-y-llene-flores-tu-casa-n676492", _WIKI + "Drosanthemum_floribundum"), hours=(6, 8), spacing=40, tips=("Las heladas fuertes lo queman: en invierno, tapalo de noche o acercalo a una pared.",)),
    _row("Sedum", "Two-row stonecrop", "m", "Phedimus spurius", "Crassulaceae", (12, 60), 2, (6.0, 7.8), "#B8596A", "🌸", ("fasciculada", (8, 15), (30, 60)), (_NC + "sedum-spurium/",), hours=(4, 7), spacing=30, people=True, note="Toxicidad baja: puede caer mal al estómago si se come.", tox=("alta", _NC + "sedum-spurium/")),
    # --- Trees and palms ----------------------------------------------------------------------------
    _row("Gomero altissima", "Council tree", "m", "Ficus altissima", "Moraceae", (250, 120), 4, (6.0, 7.5), "#A4BE46", "🪴", ("fasciculada", (40, 80), (100, 200)), (_RHS + "158823/ficus-altissima/details",), cycle="tree", **_ROOM, people=True, pets=True, note=_FICUS, tox=("media", _ASPCA + "fig"), tips=(BRIGHT_ROOM_TIP_M, UNDER_ROOF_TIP)),
    _row("Ficus lyrata", "Fiddle-leaf fig", "m", "Ficus lyrata", "Moraceae", (250, 120), 4, (5.8, 7.0), "#4E8242", "🪴", ("fasciculada", (40, 80), (80, 150)), (_NC + "ficus-lyrata/",), cycle="tree", **_ROOM, people=True, pets=True, note=_FICUS, tox=("alta", _NC + "ficus-lyrata/"), tips=(BRIGHT_ROOM_TIP_M, UNDER_ROOF_TIP)),
    _row("Ficus benjamina", "Weeping fig", "m", "Ficus benjamina", "Moraceae", (250, 150), 4, (6.0, 7.5), "#8FB07A", "🪴", ("fasciculada", (40, 80), (120, 250)), (_NC + "ficus-benjamina/",), cycle="tree", **_ROOM, people=True, pets=True, note=_FICUS, tox=("alta", _ASPCA + "weeping-fig"), tips=("Si lo cambiás de lugar tira hojas: elegile un sitio con luz y dejalo ahí.", UNDER_ROOF_TIP)),
    _row("Pachira", "Money tree", "f", "Pachira aquatica", "Malvaceae", (200, 100), 5, (6.0, 7.5), "#5FA85A", "🪴", ("pivotante", (40, 80), (80, 150)), (_NC + "pachira-aquatica/", _ASPCA + "money-tree"), cycle="tree", **_ROOM, tips=(BRIGHT_ROOM_TIP, UNDER_ROOF_TIP)),
    _row("Picea azul", "Blue spruce", "f", "Picea pungens", "Pinaceae", (1200, 450), 6, (6.0, 7.5), "#7FA3AC", "🌲", ("fasciculada", (60, 120), (300, 600)), (_NC + "picea-pungens/",), cycle="tree", hours=(6, 8), tips=("Viene de zonas frías: en verano necesita riego seguido, sobre todo los primeros años.",)),
    _row("Seafortia", "King palm", "f", "Archontophoenix cunninghamiana", "Arecaceae", (700, 350), 6, (6.0, 7.5), "#5C9A58", "🌴", ("fasciculada", (60, 100), (100, 200)), (_UF + "EP009", _RHS + "1477/details"), cycle="tree", hours=(4, 6), indoor=True, shade=True, tips=("Las heladas la dañan: de chica va en maceta, bajo techo en invierno.",)),
    _row("Palmera fénix", "Pygmy date palm", "f", "Phoenix roebelenii", "Arecaceae", (200, 150), 5, (5.5, 7.8), "#6F9A54", "🌴", ("fasciculada", (40, 80), (70, 130)), (_NC + "phoenix-roebelenii/", _RHS + "12771/phoenix-roebelenii/details"), cycle="tree", hours=(4, 6), indoor=True, tips=("Las heladas la dañan: va en maceta, bajo techo en invierno.", "Ojo al podarla: las hojas de abajo tienen espinas duras.")),
    _row("Nolina", "Ponytail palm", "f", "Beaucarnea recurvata", "Asparagaceae", (180, 100), 2, (6.0, 7.8), "#8FA85A", "🌴", ("fasciculada", (25, 50), (40, 80)), (_NC + "beaucarnea-recurvata/",), cycle="tree", indoor=True, hours=(4, 6), tips=("Guarda agua en la base: con poco riego alcanza.", UNDER_ROOF_TIP)),
    _row("Strelitzia nicolai", "Giant bird of paradise", "f", "Strelitzia nicolai", "Strelitziaceae", (300, 150), 5, (6.0, 7.5), "#4C8C6E", "🌴", ("rizoma", (40, 80), (80, 150)), (_NC + "strelitzia-nicolai/",), cycle="tree", indoor=True, hours=(3, 6), people=True, pets=True, note="Los frutos y las semillas caen mal si se comen, a personas y mascotas.", tox=("alta", _NC + "strelitzia-nicolai/"), tips=(UNDER_ROOF_TIP,)),
    _row("Monstera", "Swiss cheese plant", "f", "Monstera deliciosa", "Araceae", (180, 120), 5, (6.0, 7.5), "#3A7A4A", "🌿", ("fasciculada", (25, 50), (40, 80)), (_NC + "monstera-deliciosa/",), cycle="climber", **_ROOM, people=True, pets=True, note=_AROID, tox=("alta", _ASPCA + "cutleaf-philodendron", _NC + "monstera-deliciosa/"), tips=(BRIGHT_ROOM_TIP, UNDER_ROOF_TIP)),
]  # fmt: skip

# Years to the size drawn on the plan (approximate, for plants that take
# years to get there).
YEARS_VIVERO = {
    "Ficus altissima": 6,
    "Ficus lyrata": 6,
    "Ficus benjamina": 6,
    "Pachira aquatica": 6,
    "Picea pungens": 20,
    "Archontophoenix cunninghamiana": 12,
    "Phoenix roebelenii": 10,
    "Beaucarnea recurvata": 12,
    "Strelitzia nicolai": 6,
}
YEARS_SRC = "Aproximado: años típicos hasta el tamaño del plano, sin fuente propia."


def plant_kwargs_vivero(entry):
    """Model field values for a ``PLANTS_VIVERO`` entry."""
    kw = plant_kwargs_v4(entry)
    years = YEARS_VIVERO.get(entry["scientific_name"])
    if years:
        kw["years_to_adult"] = years
        kw["sources"]["growth"] = YEARS_SRC
    return kw
