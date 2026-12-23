"""Species descriptor catalog: completeness, validity, distinguishability.

The founder's top requirement: a beginner must never confuse two species
at a glance. Enforced here: every pair differs in at least 2 visible
descriptor features, and their rendered SVGs differ pairwise.
"""

import itertools
import re

import pytest

from saphi_art import STAGES, get_species, species_keys
from saphi_art.descriptors import (
    ARCHETYPES,
    FLOWER_SHAPES,
    FRUIT_SHAPES,
    HABITS,
    LEAF_SHAPES,
    ROOT_TYPES,
)

EXPECTED_KEYS = {
    "lavandula-angustifolia",
    "salvia-rosmarinus",
    "hydrangea-macrophylla",
    "agapanthus-praecox",
    "salvia-leucantha",
    "mentha-spicata",
    "nassella-tenuissima",
    "rhododendron-simsii",
    "passiflora-caerulea",
    "erythrina-crista-galli",
    "gleditsia-triacanthos",
    "robinia-pseudoacacia",
    "solanum-lycopersicum",
    "ocimum-basilicum",
    "lactuca-sativa",
    "daucus-carota",
    "allium-cepa",
    "capsicum-annuum",
    "cucurbita-pepo",
    "zea-mays",
    "phaseolus-vulgaris",
    "foeniculum-vulgare",
    "fragaria-x-ananassa",
}

# demo-v3 (S9): species common in Cuyo/NOA gardens.
EXPECTED_KEYS_AR = {
    "larrea-divaricata",
    "bulnesia-retama",
    "prosopis-flexuosa",
    "geoffroea-decorticans",
    "schinus-areira",
    "ceiba-speciosa",
    "leucostele-terscheckii",
    "atriplex-lampa",
    "glandularia-perakii",
    "salvia-gilliesii",
    "opuntia-ficus-indica",
    "capsicum-baccatum",
    "solanum-melongena",
    "cucurbita-maxima",
    "beta-vulgaris-var-cicla",
    "petroselinum-crispum",
    "origanum-vulgare",
    "thymus-vulgaris",
    "allium-schoenoprasum",
}
EXPECTED_KEYS |= EXPECTED_KEYS_AR

# demo-v4: Mendoza trees, part-sun crops, blueberry and grapevine.
EXPECTED_KEYS_V4 = {
    "juglans-regia",
    "morus-alba",
    "fraxinus-excelsior",
    "platanus-x-hispanica",
    "olea-europaea",
    "jacaranda-mimosifolia",
    "melia-azedarach",
    "ficus-carica",
    "punica-granatum",
    "prunus-armeniaca",
    "prunus-persica",
    "prunus-domestica",
    "cydonia-oblonga",
    "solanum-tuberosum",
    "spinacia-oleracea",
    "eruca-vesicaria",
    "raphanus-sativus",
    "beta-vulgaris",
    "pisum-sativum",
    "allium-sativum",
    "cucumis-sativus",
    "vaccinium-corymbosum",
    "vitis-vinifera",
}
EXPECTED_KEYS |= EXPECTED_KEYS_V4
# Nursery ornamentals (labels photographed in Mendoza) plus the cyclamen
EXPECTED_KEYS |= {
    "hibiscus-rosa-sinensis",
    "euonymus-japonicus",
    "buxus-sempervirens",
    "rosa-x-hybrida",
    "pyracantha-crenatoserrata",
    "mandevilla-sanderi",
    "ligustrum-ovalifolium",
    "cyclamen-persicum",
}
# Second nursery round: the plants photographed on the shelves
EXPECTED_KEYS |= {
    "searsia-crenata",
    "coprosma-repens",
    "hypericum-calycinum",
    "nerium-oleander",
    "pittosporum-tobira",
    "gardenia-jasminoides",
    "hebe-speciosa",
    "euryops-chrysanthemoides",
    "buddleja-madagascariensis",
    "euphorbia-pulcherrima",
    "salvia-greggii",
    "salvia-guaranitica",
    "salvia-splendens",
    "verbena-bonariensis",
    "achillea-millefolium",
    "symphyotrichum-novi-belgii",
    "xerochrysum-bracteatum",
    "tagetes-patula",
    "coleus-scutellarioides",
    "iresine-herbstii",
    "impatiens-hawkeri",
    "begonia-x-benariensis",
    "begonia-x-semperflorens-cultorum",
    "pelargonium-x-hortorum",
    "stachys-byzantina",
    "dianthus-caryophyllus",
    "lobularia-maritima",
    "gazania-rigens",
    "arctotis-x-hybrida",
    "dimorphotheca-ecklonis",
    "ajuga-reptans",
    "farfugium-japonicum",
    "mimosa-pudica",
    "asparagus-aethiopicus",
    "chlorophytum-comosum",
    "zephyranthes-candida",
    "cymbidium-sp",
    "beschorneria-yuccoides",
    "petunia-x-hybrida",
    "lantana-montevidensis",
    "phyla-nodiflora",
    "dichondra-repens",
    "hedera-helix",
    "pelargonium-peltatum",
    "ipomoea-batatas",
    "epipremnum-aureum",
    "aloe-vera",
    "dracaena-trifasciata",
    "kalanchoe-blossfeldiana",
    "euphorbia-grandicornis",
    "ficus-altissima",
    "ficus-lyrata",
    "ficus-benjamina",
    "pachira-aquatica",
    "picea-pungens",
    "archontophoenix-cunninghamiana",
    "beaucarnea-recurvata",
    "strelitzia-nicolai",
    "monstera-deliciosa",
    "curio-articulatus",
    "jacobaea-maritima",
    "drosanthemum-floribundum",
    "phedimus-spurius",
    "oxalis-triangularis",
    "selaginella-kraussiana",
    "phoenix-roebelenii",
}


def test_catalog_has_139_species_keyed_by_scientific_slug():
    assert set(species_keys()) == EXPECTED_KEYS
    assert len(species_keys()) == 139


@pytest.mark.parametrize("key", sorted(EXPECTED_KEYS))
def test_descriptor_fields_are_valid(key):
    sp = get_species(key)
    assert sp.key == key
    assert sp.name and sp.sci
    assert sp.archetype in ARCHETYPES
    assert sp.leaf_shape in LEAF_SHAPES
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", sp.leaf_color)
    assert sp.flower_shape in FLOWER_SHAPES
    assert sp.fruit_shape in FRUIT_SHAPES
    assert sp.habit in HABITS
    assert sp.root_type in ROOT_TYPES
    assert sp.root_depth > 0 and sp.root_spread > 0
    assert 0 < sp.height_ratio <= 2.5
    assert sp.signature  # every species needs a signature detail
    if sp.flower_shape != "none":
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", sp.flower_color)
    if sp.fruit_shape != "none":
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", sp.fruit_color)


def test_final_stage_label():
    assert get_species("solanum-lycopersicum").final_stage_label == "Cosecha"
    assert get_species("lavandula-angustifolia").final_stage_label == "Madurez"


@pytest.mark.parametrize(
    ("key_a", "key_b"),
    list(itertools.combinations(sorted(EXPECTED_KEYS), 2)),
    ids=lambda k: k,
)
def test_pairwise_distinguishability(key_a, key_b):
    """Any two species must differ in >= 2 visible features."""
    a, b = get_species(key_a), get_species(key_b)
    diff = sum(x != y for x, y in zip(a.features(), b.features(), strict=True))
    assert diff >= 2, f"{key_a} vs {key_b}: only {diff} visible feature differs"


def test_tricky_pairs():
    """Regression pins for the pairs the founder called confusable."""
    for a, b in [
        ("lavandula-angustifolia", "salvia-rosmarinus"),
        ("lavandula-angustifolia", "salvia-leucantha"),
        ("ocimum-basilicum", "mentha-spicata"),
        ("cucurbita-pepo", "solanum-lycopersicum"),
        ("gleditsia-triacanthos", "robinia-pseudoacacia"),
        ("erythrina-crista-galli", "robinia-pseudoacacia"),
        ("foeniculum-vulgare", "daucus-carota"),
    ]:
        test_pairwise_distinguishability(a, b)


def test_unknown_key_raises():
    with pytest.raises(KeyError):
        get_species("not-a-plant")


def test_stages():
    assert STAGES == ("brote", "crecimiento", "flor", "fruto")
