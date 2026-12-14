"""Species descriptors: the data behind the procedural illustrations.

Adding a species is data-only work: append one ``Species`` entry to
``SPECIES`` keyed by a slug of its scientific name. The archetype picks
the skeleton; the leaf/flower/fruit/root fields pick the identity parts.
See docs/plant-art.md for the full format reference.
"""

from dataclasses import dataclass

STAGES = ("brote", "crecimiento", "flor", "fruto")
STAGE_LABELS = {
    "brote": "Brote",
    "crecimiento": "Crecimiento",
    "flor": "Flor",
    "fruto": "Fruto",
}

ARCHETYPES = (
    "tree",
    "shrub",
    "perennial",
    "climber",
    "grass",
    "bulb-strap",
    "veg-leaf",
    "veg-bush",
    "veg-vine",
    "veg-root",
    "aromatic",
    "tall-crop",
)
LEAF_SHAPES = (
    "needle",
    "linear",
    "lanceolate",
    "ovate",
    "ovate-serrate",
    "round",
    "lobed",
    "pinnate",
    "trifoliate",
    "strap",
    "feathery",
)
FLOWER_SHAPES = (
    "none",
    "spike",
    "whorl",
    "umbel",
    "globe",
    "mophead",
    "cup",
    "trumpet",
    "star",
    "complex",
    "pea",
    "curved-spike",
    "raceme",
    "plume",
    "tassel",
)
FRUIT_SHAPES = (
    "none",
    "round",
    "blocky",
    "elongated",
    "ear",
    "pod",
    "berry",
    "capsule",
    "dry-spike",
    "bulb-shoulder",
    "root-shoulder",
    "runner",
)
ROOT_TYPES = ("taproot", "fibrous", "rhizome", "bulb", "tuberous")
HABITS = ("upright", "cushion", "creeping", "twinning", "rosette", "clump", "canopy")
SPROUT_SHAPES = (
    "needle-pair",  # two upright needles (lavender/rosemary; color tells them apart)
    "strap",  # one hollow strap (onion)
    "strap-clump",  # a fan of flat straps (agapanthus)
    "blade",  # one grass blade plus sheath (corn)
    "thread-tuft",  # a tuft of hair-thin leaves (flechilla)
    "kidney",  # two big kidney cotyledons on a hooked stem (bean)
    "oval",  # two big oval cotyledons (squash)
    "narrow-true",  # narrow cotyledons + first serrated true leaf (tomato)
    "feathery",  # first leaves already feathery (carrot, fennel)
    "rosette",  # a tiny round-leaf rosette (lettuce)
    "pair",  # a pair of true-shaped leaves (basil, pepper, shrubs)
    "square-pair",  # opposite pairs on a chunky square stem (mint)
    "tendril",  # leaf pair plus a coiled tendril (passionflower)
    "twig",  # woody twig bearing the species leaf (trees)
    "trifoliate",  # trifoliate leaves on long petioles (strawberry)
)
CROWN_SHAPES = ("round", "spread", "airy")

# Species a beginner could mix up, kept here so the gallery can show them
# side by side and tests can enforce they are actually distinguishable.
CONFUSABLE_GROUPS = (
    ("lavandula-angustifolia", "salvia-leucantha", "salvia-rosmarinus"),
    ("erythrina-crista-galli", "gleditsia-triacanthos", "robinia-pseudoacacia"),
    ("ocimum-basilicum", "mentha-spicata"),
    ("solanum-lycopersicum", "cucurbita-pepo", "capsicum-annuum"),
    ("foeniculum-vulgare", "daucus-carota"),
)


@dataclass(frozen=True)
class Species:
    """Visible identity of one species. All colors are hex #RRGGBB."""

    key: str
    name: str
    sci: str
    archetype: str
    leaf_shape: str
    leaf_color: str
    flower_shape: str = "none"
    flower_color: str = "#C9C9C9"
    fruit_shape: str = "none"
    fruit_color: str = "#C9C9C9"
    root_type: str = "fibrous"
    root_color: str = "#8A6B4E"
    root_depth: int = 40  # cm, typical rooting depth
    root_spread: int = 40  # cm, typical lateral reach
    habit: str = "upright"
    height_ratio: float = 1.0  # drawn height relative to the archetype norm
    edible: bool = False  # final stage is a harvest ("Cosecha") not senescence
    sprout: str = "pair"  # seedling shape at the "brote" stage
    crown: str = "round"  # crown silhouette for trees: round/spread/airy
    signature: str = ""
    accent: str = "#7A9A6E"  # the catalog swatch color (apps.catalog seed "color")

    @property
    def final_stage_label(self) -> str:
        return "Cosecha" if self.edible else "Madurez"

    def features(self) -> tuple:
        """Visible identity vector used by the distinguishability test."""
        return (
            self.archetype,
            self.leaf_shape,
            self.leaf_color,
            self.flower_shape,
            self.flower_color,
            self.fruit_shape,
            self.fruit_color,
            self.habit,
            self.sprout,
            self.crown,
        )


def stage_label(sp: Species, stage: str) -> str:
    """Spanish label for a stage; the last one depends on edible use."""
    if stage == "fruto":
        return sp.final_stage_label
    return STAGE_LABELS[stage]


def _sp(key, name, sci, **kw) -> Species:
    return Species(key=key, name=name, sci=sci, **kw)


SPECIES = {
    sp.key: sp
    for sp in (
        # --- Ornamentals -------------------------------------------------
        _sp(
            "lavandula-angustifolia",
            "Lavanda",
            "Lavandula angustifolia",
            accent="#8A78B8",
            archetype="aromatic",
            leaf_shape="needle",
            leaf_color="#5E9E52",
            flower_shape="spike",
            flower_color="#7B5CA8",
            fruit_shape="dry-spike",
            fruit_color="#9A8A70",
            root_type="fibrous",
            root_depth=45,
            root_spread=40,
            habit="cushion",
            sprout="needle-pair",
            signature="purple flower spikes over grey-green needle cushions",
        ),
        _sp(
            "salvia-rosmarinus",
            "Romero",
            "Salvia rosmarinus",
            accent="#5E8C6A",
            archetype="shrub",
            leaf_shape="needle",
            leaf_color="#56705E",
            flower_shape="star",
            flower_color="#9DB4E8",
            fruit_shape="capsule",
            fruit_color="#8A7A5E",
            root_type="fibrous",
            root_depth=60,
            root_spread=60,
            habit="upright",
            height_ratio=1.1,
            sprout="needle-pair",
            signature="small blue flowers on dark needle-covered woody stems",
        ),
        _sp(
            "hydrangea-macrophylla",
            "Hortensia",
            "Hydrangea macrophylla",
            accent="#6C8EC4",
            archetype="shrub",
            leaf_shape="ovate-serrate",
            leaf_color="#5A9A4E",
            flower_shape="mophead",
            flower_color="#7C9BD4",
            fruit_shape="capsule",
            fruit_color="#A08A6E",
            root_type="fibrous",
            root_depth=45,
            root_spread=70,
            habit="upright",
            signature="blue mophead flower domes over big serrated leaves",
        ),
        _sp(
            "agapanthus-praecox",
            "Agapanto",
            "Agapanthus praecox",
            accent="#4F6FB0",
            archetype="bulb-strap",
            leaf_shape="strap",
            leaf_color="#3F7A55",
            flower_shape="umbel",
            flower_color="#5E7FC4",
            fruit_shape="capsule",
            fruit_color="#8A9A6E",
            root_type="tuberous",
            root_color="#B59A78",
            root_depth=35,
            root_spread=40,
            habit="clump",
            sprout="strap-clump",
            signature="blue umbel on a tall bare stalk over strap leaves",
        ),
        _sp(
            "salvia-leucantha",
            "Salvia mexicana",
            "Salvia leucantha",
            accent="#9A4F86",
            archetype="perennial",
            leaf_shape="lanceolate",
            leaf_color="#7A9A72",
            flower_shape="curved-spike",
            flower_color="#9A5FA8",
            fruit_shape="dry-spike",
            fruit_color="#9A8A70",
            root_type="fibrous",
            root_depth=40,
            root_spread=45,
            habit="upright",
            signature="velvety purple spikes over grey-green lanceolate leaves",
        ),
        _sp(
            "mentha-spicata",
            "Menta",
            "Mentha spicata",
            accent="#3E9A6E",
            archetype="aromatic",
            leaf_shape="ovate-serrate",
            leaf_color="#3E8A5E",
            flower_shape="whorl",
            flower_color="#C9A8C9",
            fruit_shape="dry-spike",
            fruit_color="#9A8A70",
            root_type="rhizome",
            root_depth=30,
            root_spread=90,
            habit="creeping",
            height_ratio=0.6,
            sprout="square-pair",
            signature="creeping square stems with serrated leaves and lilac whorls",
        ),
        _sp(
            "nassella-tenuissima",
            "Flechilla",
            "Nassella tenuissima",
            accent="#B79B5C",
            archetype="grass",
            leaf_shape="linear",
            leaf_color="#B9A96E",
            flower_shape="plume",
            flower_color="#D9C98F",
            fruit_shape="dry-spike",
            fruit_color="#C9B98A",
            root_type="fibrous",
            root_depth=35,
            root_spread=30,
            habit="clump",
            height_ratio=1.1,
            sprout="thread-tuft",
            signature="feathery golden plumes over fine arching blades",
        ),
        _sp(
            "rhododendron-simsii",
            "Azalea",
            "Rhododendron simsii",
            accent="#C9607F",
            archetype="shrub",
            leaf_shape="ovate",
            leaf_color="#2E5638",
            flower_shape="cup",
            flower_color="#D4668C",
            fruit_shape="capsule",
            fruit_color="#8A7A5E",
            root_type="fibrous",
            root_depth=40,
            root_spread=60,
            habit="upright",
            height_ratio=0.9,
            signature="pink cup flowers packed over glossy ovate leaves",
        ),
        _sp(
            "passiflora-caerulea",
            "Mburucuyá",
            "Passiflora caerulea",
            accent="#5B7FB5",
            archetype="climber",
            leaf_shape="lobed",
            leaf_color="#4E7A45",
            flower_shape="complex",
            flower_color="#6A7FD4",
            fruit_shape="berry",
            fruit_color="#E8963E",
            root_type="fibrous",
            root_depth=50,
            root_spread=60,
            habit="twinning",
            height_ratio=1.3,
            sprout="tendril",
            signature="blue-white corona flower and coiled tendrils",
        ),
        # --- Trees --------------------------------------------------------
        _sp(
            "erythrina-crista-galli",
            "Ceibo",
            "Erythrina crista-galli",
            accent="#B5452F",
            archetype="tree",
            leaf_shape="trifoliate",
            leaf_color="#4E8A52",
            flower_shape="pea",
            flower_color="#C33B2B",
            fruit_shape="pod",
            fruit_color="#5A4632",
            root_type="taproot",
            root_depth=120,
            root_spread=200,
            habit="canopy",
            height_ratio=1.0,
            sprout="twig",
            crown="spread",
            signature="red pea-flower clusters on the national tree",
        ),
        _sp(
            "gleditsia-triacanthos",
            "Acacia negra",
            "Gleditsia triacanthos",
            accent="#4A5638",
            archetype="tree",
            leaf_shape="pinnate",
            leaf_color="#55663C",
            flower_shape="none",
            fruit_shape="pod",
            fruit_color="#4A3A28",
            root_type="taproot",
            root_depth=140,
            root_spread=260,
            habit="canopy",
            height_ratio=1.2,
            sprout="twig",
            crown="airy",
            signature="dark fine pinnate canopy with trunk thorns and long dark pods",
        ),
        _sp(
            "robinia-pseudoacacia",
            "Acacia blanca",
            "Robinia pseudoacacia",
            accent="#8E9E6A",
            archetype="tree",
            leaf_shape="pinnate",
            leaf_color="#7E9A5E",
            flower_shape="raceme",
            flower_color="#EFEAE0",
            fruit_shape="pod",
            fruit_color="#7A6248",
            root_type="taproot",
            root_depth=130,
            root_spread=240,
            habit="canopy",
            height_ratio=1.25,
            sprout="twig",
            crown="round",
            signature="light pinnate canopy with hanging white flower racemes",
        ),
        # --- Edibles ------------------------------------------------------
        _sp(
            "solanum-lycopersicum",
            "Tomate",
            "Solanum lycopersicum",
            accent="#C8553D",
            archetype="veg-vine",
            leaf_shape="pinnate",
            leaf_color="#4E8A4A",
            flower_shape="star",
            flower_color="#F0C93E",
            fruit_shape="round",
            fruit_color="#D4523A",
            root_type="fibrous",
            root_depth=50,
            root_spread=50,
            habit="upright",
            sprout="narrow-true",
            edible=True,
            signature="yellow star flowers and round red fruit clusters",
        ),
        _sp(
            "ocimum-basilicum",
            "Albahaca",
            "Ocimum basilicum",
            accent="#4E9A5B",
            archetype="aromatic",
            leaf_shape="ovate",
            leaf_color="#5FAE62",
            flower_shape="spike",
            flower_color="#EFEAD8",
            fruit_shape="capsule",
            fruit_color="#8A9A6E",
            root_type="taproot",
            root_depth=30,
            root_spread=25,
            habit="upright",
            height_ratio=0.55,
            sprout="pair",
            edible=True,
            signature="bright green soft ovate leaves, small white flower spike",
        ),
        _sp(
            "lactuca-sativa",
            "Lechuga",
            "Lactuca sativa",
            accent="#86B852",
            archetype="veg-leaf",
            leaf_shape="round",
            leaf_color="#93C060",
            flower_shape="tassel",
            flower_color="#E8D97E",
            fruit_shape="capsule",
            fruit_color="#B8A878",
            root_type="taproot",
            root_depth=25,
            root_spread=20,
            habit="rosette",
            height_ratio=0.4,
            sprout="rosette",
            edible=True,
            signature="low ruffled rosette of pale round leaves",
        ),
        _sp(
            "daucus-carota",
            "Zanahoria",
            "Daucus carota subsp. sativus",
            accent="#D98236",
            archetype="veg-root",
            leaf_shape="feathery",
            leaf_color="#4E9A55",
            flower_shape="umbel",
            flower_color="#F0EDE2",
            fruit_shape="root-shoulder",
            fruit_color="#D98236",
            root_type="taproot",
            root_color="#D98236",
            root_depth=30,
            root_spread=15,
            habit="upright",
            height_ratio=0.5,
            sprout="feathery",
            edible=True,
            signature="fine feathery fronds and an orange shoulder at the soil line",
        ),
        _sp(
            "allium-cepa",
            "Cebolla",
            "Allium cepa",
            accent="#B49A6E",
            archetype="bulb-strap",
            leaf_shape="strap",
            leaf_color="#6EA860",
            flower_shape="globe",
            flower_color="#E8E0F0",
            fruit_shape="bulb-shoulder",
            fruit_color="#B49A6E",
            root_type="bulb",
            root_color="#C9B08A",
            root_depth=25,
            root_spread=15,
            habit="clump",
            height_ratio=0.7,
            sprout="strap",
            edible=True,
            signature="hollow upright strap leaves and a round white flower globe",
        ),
        _sp(
            "capsicum-annuum",
            "Morrón",
            "Capsicum annuum",
            accent="#D29A2E",
            archetype="veg-bush",
            leaf_shape="ovate",
            leaf_color="#2F6A3A",
            flower_shape="star",
            flower_color="#F0EDE6",
            fruit_shape="blocky",
            fruit_color="#D9892B",
            root_type="fibrous",
            root_depth=40,
            root_spread=45,
            habit="upright",
            height_ratio=0.8,
            sprout="pair",
            edible=True,
            signature="white star flowers and blocky red peppers",
        ),
        _sp(
            "cucurbita-pepo",
            "Zapallito",
            "Cucurbita pepo",
            accent="#3E7A45",
            archetype="veg-bush",
            leaf_shape="lobed",
            leaf_color="#4E8A4E",
            flower_shape="trumpet",
            flower_color="#F0B93E",
            fruit_shape="round",
            fruit_color="#4E7A3E",
            root_type="fibrous",
            root_depth=45,
            root_spread=80,
            habit="creeping",
            height_ratio=0.7,
            sprout="oval",
            edible=True,
            signature="huge lobed leaves, big yellow trumpet flowers, green squash",
        ),
        _sp(
            "zea-mays",
            "Maíz",
            "Zea mays",
            accent="#D8B640",
            archetype="tall-crop",
            leaf_shape="strap",
            leaf_color="#5E9A4A",
            flower_shape="tassel",
            flower_color="#D9C97E",
            fruit_shape="ear",
            fruit_color="#E0B84A",
            root_type="fibrous",
            root_depth=50,
            root_spread=40,
            habit="upright",
            height_ratio=1.4,
            sprout="blade",
            edible=True,
            signature="tall stalk with tassel on top and a husked ear midway",
        ),
        _sp(
            "phaseolus-vulgaris",
            "Chaucha",
            "Phaseolus vulgaris",
            accent="#6E9A4A",
            archetype="climber",
            leaf_shape="trifoliate",
            leaf_color="#5E9A4E",
            flower_shape="pea",
            flower_color="#EFEFE8",
            fruit_shape="pod",
            fruit_color="#4E8A3E",
            root_type="fibrous",
            root_depth=40,
            root_spread=30,
            habit="twinning",
            sprout="kidney",
            edible=True,
            signature="twinning vine with trifoliate leaves and green pods",
        ),
        _sp(
            "foeniculum-vulgare",
            "Hinojo",
            "Foeniculum vulgare",
            accent="#93B86E",
            archetype="aromatic",
            leaf_shape="feathery",
            leaf_color="#9ABB6E",
            flower_shape="umbel",
            flower_color="#E8C94E",
            fruit_shape="dry-spike",
            fruit_color="#B8A060",
            root_type="taproot",
            root_color="#D9CEA8",
            root_depth=50,
            root_spread=30,
            habit="upright",
            height_ratio=1.2,
            sprout="feathery",
            edible=True,
            signature="tall pale feathery stems with flat yellow umbels",
        ),
        _sp(
            "fragaria-x-ananassa",
            "Frutilla",
            "Fragaria × ananassa",
            accent="#D2475A",
            archetype="perennial",
            leaf_shape="trifoliate",
            leaf_color="#4E9A55",
            flower_shape="star",
            flower_color="#F0EDE6",
            fruit_shape="berry",
            fruit_color="#D64550",
            root_type="rhizome",
            root_depth=20,
            root_spread=50,
            habit="rosette",
            height_ratio=0.35,
            sprout="trifoliate",
            edible=True,
            signature="low trifoliate rosette, white stars and red seeded berries",
        ),
    )
}


def get_species(key: str) -> Species:
    return SPECIES[key]


def species_keys() -> tuple[str, ...]:
    return tuple(SPECIES)
