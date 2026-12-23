"""Descriptors of the second nursery round (December 2026), one row each.

Kept apart from ``descriptors`` because it is a long table and nothing
else. ``ROWS`` holds plain dicts so that module can import it without a
cycle. The drawings live in ``species_vivero``.
"""

# (key, name, scientific name, catalog colour, archetype, leaf shape, leaf
#  colour, flower shape, flower colour, fruit shape, fruit colour, (root type,
#  depth cm, spread cm), habit, seedling, signature)
_TABLE = (
    # --- Shrubs ---------------------------------------------------------------
    ("searsia-crenata", "Rhus crenata", "Searsia crenata", "#7F9C3A", "shrub", "trifoliate", "#85A53C", "raceme", "#E9E3B0", "berry", "#4A4E7A", ("fibrous", 70, 90), "upright", "trifoliate", "small scalloped leaves in threes on a dense hedge bush"),
    ("coprosma-repens", "Coprosma", "Coprosma repens", "#8A5548", "shrub", "round", "#653F36", "none", "#C9C9C9", "berry", "#E08A2E", ("fibrous", 50, 70), "upright", "pair", "varnished bronze leaves that shine like a mirror"),
    ("hypericum-calycinum", "Hypericum", "Hypericum calycinum", "#D8B02C", "shrub", "ovate", "#3F6F4B", "star", "#F0C62E", "capsule", "#9A6A44", ("rhizome", 30, 60), "creeping", "pair", "open yellow flowers over paired leaves on red stems"),
    ("nerium-oleander", "Laurel de flor", "Nerium oleander", "#D66A8E", "shrub", "lanceolate", "#4C7A5C", "cup", "#EB7F9F", "pod", "#9A7A4E", ("fibrous", 80, 120), "upright", "pair", "tall wands of long narrow leaves topped with pink flowers"),
    ("pittosporum-tobira", "Azarero", "Pittosporum tobira", "#3F8A54", "shrub", "round", "#276739", "umbel", "#F4EFD2", "capsule", "#B4562E", ("fibrous", 60, 90), "cushion", "pair", "whorls of glossy spoon leaves around cream flowers"),
    ("gardenia-jasminoides", "Jazmín del cabo", "Gardenia jasminoides", "#DDD6BE", "shrub", "ovate", "#1F5F3E", "complex", "#FBF6E8", "berry", "#E07B2C", ("fibrous", 40, 60), "upright", "pair", "creamy double flowers on dark glossy leaves"),
    ("hebe-speciosa", "Verónica", "Hebe speciosa", "#6E4FA8", "shrub", "ovate", "#537D5A", "spike", "#7A4FB4", "dry-spike", "#8A7A66", ("fibrous", 40, 60), "cushion", "pair", "short violet bottle-brush spikes at the branch tips"),
    ("euryops-chrysanthemoides", "Euryops", "Euryops chrysanthemoides", "#E0B62C", "shrub", "lobed", "#42B64A", "complex", "#F4CC2E", "capsule", "#C9B48A", ("fibrous", 45, 60), "upright", "pair", "yellow daisies held high over cut green leaves"),
    ("buddleja-madagascariensis", "Buddleia amarilla", "Buddleja madagascariensis", "#DE9A34", "shrub", "lanceolate", "#88A791", "raceme", "#EDA63C", "berry", "#7A5E96", ("fibrous", 70, 120), "canopy", "pair", "drooping orange-yellow panicles on grey felted leaves"),
    ("euphorbia-pulcherrima", "Estrella federal", "Euphorbia pulcherrima", "#C8322E", "shrub", "ovate-serrate", "#357A3A", "complex", "#BE2430", "capsule", "#8E9A5A", ("fibrous", 50, 70), "upright", "pair", "stars of scarlet leaves around tiny yellow beads"),
    ("salvia-greggii", "Salvia greggii", "Salvia greggii", "#C93A6E", "shrub", "linear", "#8AA85A", "whorl", "#D83C74", "dry-spike", "#9A7A5E", ("fibrous", 50, 60), "upright", "pair", "airy wiry bush sprinkled with magenta tube flowers"),
    # --- Leafy perennials and season flowers ------------------------------------
    ("salvia-guaranitica", "Salvia guaranítica", "Salvia guaranitica", "#2F4FB0", "perennial", "ovate-serrate", "#628F3E", "whorl", "#2E4CB4", "dry-spike", "#4A4238", ("tuberous", 40, 70), "upright", "square-pair", "deep blue tube flowers above broad green leaves"),
    ("salvia-splendens", "Coral", "Salvia splendens", "#D2322C", "perennial", "ovate-serrate", "#2E6B34", "spike", "#E0322A", "dry-spike", "#A8544A", ("fibrous", 25, 30), "upright", "square-pair", "fat scarlet spikes over dark heart leaves"),
    ("verbena-bonariensis", "Verbena bonariensis", "Verbena bonariensis", "#8A5CB0", "perennial", "lanceolate", "#6F8F4A", "umbel", "#9A62C4", "capsule", "#7A6652", ("fibrous", 40, 50), "upright", "pair", "violet buttons floating on tall bare wiry stems"),
    ("achillea-millefolium", "Achillea", "Achillea millefolium", "#CDB9A0", "perennial", "feathery", "#86A46B", "umbel", "#F2E6D4", "capsule", "#9A8058", ("rhizome", 30, 60), "clump", "feathery", "flat plates of tiny flowers over ferny leaves"),
    ("symphyotrichum-novi-belgii", "Aster", "Symphyotrichum novi-belgii", "#7B72C4", "perennial", "lanceolate", "#3F7F55", "star", "#8E82DC", "capsule", "#C4B69A", ("rhizome", 40, 50), "upright", "pair", "clouds of lilac daisies with a yellow eye in autumn"),
    ("xerochrysum-bracteatum", "Siempreviva", "Xerochrysum bracteatum", "#C24A84", "perennial", "lanceolate", "#8FA66A", "complex", "#CC4C8A", "capsule", "#D8B878", ("fibrous", 30, 30), "upright", "pair", "papery magenta flowers that keep their colour when dry"),
    ("tagetes-patula", "Tagete", "Tagetes patula", "#E0852A", "perennial", "pinnate", "#4C7A30", "globe", "#E8701E", "pod", "#8A6A3E", ("fibrous", 25, 30), "cushion", "square-pair", "orange pompoms on a low bush of cut leaves"),
    ("coleus-scutellarioides", "Cretona", "Coleus scutellarioides", "#7A2F48", "perennial", "ovate-serrate", "#7C2C46", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 25, 35), "upright", "square-pair", "wine-coloured leaves with a frilled lime edge"),
    ("iresine-herbstii", "Iresine", "Iresine herbstii", "#A8B84C", "perennial", "round", "#9ABC5B", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 25, 35), "upright", "pair", "lime leaves netted in yellow on pink stems"),
    ("impatiens-hawkeri", "Alegría Nueva Guinea", "Impatiens hawkeri", "#E2707C", "perennial", "lanceolate", "#35513A", "cup", "#F07C8A", "pod", "#8FA05A", ("fibrous", 20, 30), "cushion", "pair", "wide coral-pink flowers over dark pointed leaves"),
    ("begonia-x-benariensis", "Begonia Big", "Begonia × benariensis", "#E0607A", "perennial", "ovate", "#5C6B3A", "raceme", "#EE6E86", "pod", "#C08A6E", ("fibrous", 25, 35), "upright", "rosette", "hanging pink flowers on tall stems of lopsided leaves"),
    ("begonia-x-semperflorens-cultorum", "Begonia azúcar", "Begonia × semperflorens-cultorum", "#C23A3E", "perennial", "round", "#74402F", "cup", "#E2434A", "pod", "#B98A62", ("fibrous", 15, 20), "cushion", "rosette", "small red flowers over a mound of bronze wax leaves"),
    ("pelargonium-x-hortorum", "Malvón", "Pelargonium × hortorum", "#D23B34", "perennial", "round", "#7FB04A", "globe", "#E03A32", "pod", "#8A6A4E", ("fibrous", 30, 40), "clump", "rosette", "scarlet balls over round leaves with a brown ring"),
    ("stachys-byzantina", "Stachys", "Stachys byzantina", "#A9B8A2", "perennial", "ovate", "#A9BBA3", "spike", "#B184B4", "dry-spike", "#B8AE98", ("rhizome", 20, 40), "creeping", "rosette", "silver velvet leaves like a lamb's ear"),
    ("jacobaea-maritima", "Senecio", "Jacobaea maritima", "#B4C3C6", "perennial", "lobed", "#B3C4C2", "star", "#E8C63A", "capsule", "#C9BFA4", ("fibrous", 28, 32), "cushion", "rosette", "silver felted leaves cut like lace"),
    ("dianthus-caryophyllus", "Clavel", "Dianthus caryophyllus", "#C4344A", "perennial", "linear", "#6C9A8A", "complex", "#C02848", "pod", "#B09A68", ("fibrous", 25, 25), "cushion", "needle-pair", "frilled red flowers over blue-green grassy leaves"),
    ("lobularia-maritima", "Alyssum", "Lobularia maritima", "#D8D8D0", "perennial", "linear", "#7DAA6C", "mophead", "#FAFAF4", "capsule", "#C8BC92", ("fibrous", 15, 20), "creeping", "rosette", "a white carpet of tiny honey-scented flowers"),
    ("gazania-rigens", "Gazania", "Gazania rigens", "#E39A2C", "perennial", "linear", "#4B8850", "star", "#F29A2A", "capsule", "#D8CDB0", ("fibrous", 20, 25), "rosette", "rosette", "big striped orange daisies that close at night"),
    ("arctotis-x-hybrida", "Arctotis", "Arctotis × hybrida", "#C75A3C", "perennial", "lobed", "#94AC9C", "star", "#D9643E", "capsule", "#C9B08A", ("fibrous", 25, 30), "rosette", "rosette", "terracotta daisies over cut silver leaves"),
    ("dimorphotheca-ecklonis", "Dimorfoteca", "Dimorphotheca ecklonis", "#B9A6CE", "perennial", "ovate", "#5AA052", "star", "#E6DCF2", "capsule", "#A88E64", ("fibrous", 30, 45), "cushion", "rosette", "white daisies with a dark blue eye on a fresh green mat"),
    ("ajuga-reptans", "Ajuga", "Ajuga reptans", "#5A4E86", "perennial", "round", "#4C3F50", "spike", "#5C6CC8", "dry-spike", "#6E5A4E", ("rhizome", 15, 40), "creeping", "rosette", "blue candles over a dark purple carpet"),
    ("farfugium-japonicum", "Boina de vasco", "Farfugium japonicum", "#3E7A48", "perennial", "round", "#2C6E48", "star", "#F0CB3A", "capsule", "#D2C49A", ("rhizome", 30, 45), "clump", "rosette", "round glossy leaves the size of a beret"),
    ("mimosa-pudica", "Mimosa", "Mimosa pudica", "#C77BB4", "perennial", "pinnate", "#8CB98D", "globe", "#DC86C4", "pod", "#9A7452", ("taproot", 30, 30), "upright", "feathery", "feather leaves that fold when touched, pink powder puffs"),
    ("asparagus-aethiopicus", "Asparagus", "Asparagus aethiopicus", "#7DB04C", "perennial", "needle", "#69B83E", "star", "#F7F3EC", "berry", "#D0342C", ("tuberous", 30, 45), "clump", "thread-tuft", "arching wands of needle-fine green with red berries"),
    ("chlorophytum-comosum", "Lazo de amor", "Chlorophytum comosum", "#9CC07A", "bulb-strap", "linear", "#5FA644", "star", "#FBFBF6", "runner", "#5FA644", ("tuberous", 20, 25), "clump", "rosette", "striped ribbons with baby plants hanging from wands"),
    ("zephyranthes-candida", "Zephyranthes", "Zephyranthes candida", "#C9D6C2", "bulb-strap", "linear", "#3B8A4E", "cup", "#FDFBF6", "pod", "#7A9A5E", ("bulb", 12, 12), "clump", "strap", "white crocus-like cups that open after rain"),
    ("cymbidium-sp", "Orquídea Cymbidium", "Cymbidium sp.", "#D29AAE", "bulb-strap", "strap", "#8FAE3C", "complex", "#EBB2C2", "pod", "#8A9A52", ("fibrous", 20, 20), "clump", "strap-clump", "arching wands of waxy pink orchids"),
    ("beschorneria-yuccoides", "Beschorneria", "Beschorneria yuccoides", "#7E9C94", "bulb-strap", "strap", "#8FAEA7", "raceme", "#6FB05C", "berry", "#8E5A4A", ("fibrous", 40, 70), "rosette", "strap-clump", "a tall coral-red stalk with hanging green bells"),
    # --- Creepers and climbers ---------------------------------------------------
    ("petunia-x-hybrida", "Petunia", "Petunia × hybrida", "#B0346E", "perennial", "ovate", "#93C05C", "trumpet", "#C93478", "pod", "#A89A62", ("fibrous", 20, 30), "creeping", "pair", "wide velvet funnels tumbling over the pot"),
    ("lantana-montevidensis", "Lantana rastrera", "Lantana montevidensis", "#A46AC0", "shrub", "ovate-serrate", "#4E7A34", "umbel", "#B474D0", "berry", "#4A3A5E", ("fibrous", 50, 90), "creeping", "pair", "lilac flower buttons on trailing woody stems"),
    ("phyla-nodiflora", "Tiki tiki", "Phyla nodiflora", "#A8B896", "perennial", "lanceolate", "#79B590", "umbel", "#F2E9F0", "capsule", "#8E7A5E", ("fibrous", 15, 50), "creeping", "rosette", "tiny white lantana-like buttons on a creeping mat"),
    ("dichondra-repens", "Dichondra", "Dichondra repens", "#4F9A4A", "perennial", "round", "#3E9A40", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 10, 40), "creeping", "rosette", "a lawn of little kidney leaves"),
    ("hedera-helix", "Hiedra", "Hedera helix", "#2F6E46", "climber", "lobed", "#234F32", "none", "#C9C9C9", "berry", "#2E2B3E", ("fibrous", 40, 90), "twinning", "tendril", "dark five-pointed leaves climbing or carpeting"),
    ("pelargonium-peltatum", "Geranio hiedra", "Pelargonium peltatum", "#D86AA0", "perennial", "lobed", "#4FA466", "umbel", "#E879AE", "pod", "#9A7E58", ("fibrous", 25, 35), "creeping", "rosette", "ivy-shaped waxy leaves under pink heads"),
    ("ipomoea-batatas", "Ipomoea", "Ipomoea batatas", "#B7CC3A", "climber", "round", "#B4D038", "none", "#C9C9C9", "none", "#C9C9C9", ("tuberous", 30, 60), "creeping", "oval", "electric lime heart leaves spilling everywhere"),
    ("epipremnum-aureum", "Potus", "Epipremnum aureum", "#6FA83E", "climber", "ovate", "#66A840", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 20, 30), "creeping", "oval", "big heart leaves splashed with gold on long vines"),
    # --- Succulents ----------------------------------------------------------------
    ("aloe-vera", "Aloe vera", "Aloe vera", "#7FA878", "succulent", "strap", "#7FB08A", "spike", "#EDB040", "dry-spike", "#A08A5E", ("fibrous", 20, 40), "rosette", "strap-clump", "thick toothed blades flecked with white"),
    ("dracaena-trifasciata", "Sansevieria", "Dracaena trifasciata", "#5E8A5A", "succulent", "strap", "#4F7E56", "none", "#C9C9C9", "none", "#C9C9C9", ("rhizome", 20, 25), "upright", "strap", "upright swords banded in dark green with a yellow edge"),
    ("kalanchoe-blossfeldiana", "Kalanchoe", "Kalanchoe blossfeldiana", "#E0582E", "succulent", "round", "#3C7D3C", "umbel", "#EE5E2C", "capsule", "#9A6E4E", ("fibrous", 15, 20), "cushion", "rosette", "bunches of orange stars over scalloped fleshy leaves"),
    ("euphorbia-grandicornis", "Euforbia", "Euphorbia grandicornis", "#5E9A44", "succulent", "succulent", "#5CA03C", "cup", "#E8C83A", "berry", "#B8402E", ("fibrous", 30, 40), "upright", "cactus-nub", "pinched winged stems edged with long paired spines"),
    ("curio-articulatus", "As de basto", "Curio articulatus", "#7FA394", "succulent", "succulent", "#86AB9C", "globe", "#F4EFE6", "capsule", "#D8CDB4", ("tuberous", 20, 30), "upright", "cactus-nub", "jointed blue-green clubs like the ace on a Spanish card"),
    ("drosanthemum-floribundum", "Manto de la Virgen", "Drosanthemum floribundum", "#D77FC0", "succulent", "linear", "#7E9F7C", "star", "#E588CC", "capsule", "#B79A72", ("fibrous", 15, 45), "creeping", "pair", "a trailing mat of tiny fleshy leaves buried in pink stars"),
    ("phedimus-spurius", "Sedum", "Phedimus spurius", "#B8596A", "succulent", "round", "#7FA04A", "umbel", "#DC6C92", "capsule", "#8A4A3C", ("fibrous", 12, 45), "creeping", "rosette", "round fleshy leaves rimmed in red on creeping stems"),
    ("oxalis-triangularis", "Oxalis", "Oxalis triangularis", "#6E3B52", "perennial", "trifoliate", "#643254", "cup", "#EBC6DA", "pod", "#8E6A5A", ("rhizome", 15, 30), "clump", "trifoliate", "purple three-cornered clover leaves and pale pink cups"),
    ("selaginella-kraussiana", "Licopodio", "Selaginella kraussiana", "#7DBB45", "perennial", "feathery", "#A9DB2E", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 8, 30), "creeping", "feathery", "a mossy bright green mat that loves shade"),
    # --- Trees and palms ---------------------------------------------------------------
    ("ficus-altissima", "Gomero altissima", "Ficus altissima", "#A4BE46", "tree", "ovate", "#4A8A34", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 60, 150), "upright", "twig", "broad leaves painted lime with a green heart"),
    ("ficus-lyrata", "Ficus lyrata", "Ficus lyrata", "#4E8242", "tree", "round", "#2B4E22", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 60, 120), "upright", "twig", "huge violin-shaped leaves with pale veins"),
    ("ficus-benjamina", "Ficus benjamina", "Ficus benjamina", "#8FB07A", "tree", "ovate", "#62924E", "none", "#C9C9C9", "none", "#C9C9C9", ("fibrous", 60, 180), "canopy", "twig", "a weeping head of small leaves edged in cream"),
    ("pachira-aquatica", "Pachira", "Pachira aquatica", "#5FA85A", "tree", "lobed", "#7EC47A", "none", "#C9C9C9", "none", "#C9C9C9", ("taproot", 60, 120), "upright", "twig", "a braided trunk under open hands of leaflets"),
    ("picea-pungens", "Picea azul", "Picea pungens", "#7FA3AC", "tree", "needle", "#7298A2", "none", "#C9C9C9", "capsule", "#B08A5C", ("fibrous", 90, 300), "canopy", "needle-pair", "a silver-blue cone of stiff tiers"),
    ("archontophoenix-cunninghamiana", "Seafortia", "Archontophoenix cunninghamiana", "#5C9A58", "palm", "feathery", "#3F8E46", "raceme", "#C59AD0", "berry", "#C93A34", ("fibrous", 80, 150), "canopy", "blade", "a slim ringed trunk under arching feather fronds"),
    ("phoenix-roebelenii", "Palmera fénix", "Phoenix roebelenii", "#6F9A54", "palm", "feathery", "#5B8F48", "raceme", "#F0E3B8", "berry", "#4A3040", ("fibrous", 60, 110), "canopy", "blade", "a small palm with a shaggy trunk and soft arching fronds"),
    ("beaucarnea-recurvata", "Nolina", "Beaucarnea recurvata", "#8FA85A", "palm", "linear", "#7EA24A", "plume", "#EFE6C8", "none", "#8FA85A", ("fibrous", 40, 60), "upright", "thread-tuft", "a bottle-swollen foot and a fountain of thin leaves"),
    ("strelitzia-nicolai", "Strelitzia nicolai", "Strelitzia nicolai", "#4C8C6E", "palm", "strap", "#4A9470", "complex", "#F4F2EE", "capsule", "#C98A3A", ("rhizome", 60, 100), "clump", "blade", "a fan of banana-like leaves with a white bird flower"),
    ("monstera-deliciosa", "Monstera", "Monstera deliciosa", "#3A7A4A", "climber", "round", "#3A8450", "complex", "#F3ECCB", "dry-spike", "#8FA860", ("fibrous", 40, 60), "clump", "oval", "huge heart leaves cut open to the rib"),
)  # fmt: skip

_FIELDS = (
    "key", "name", "sci", "accent", "archetype", "leaf_shape", "leaf_color", "flower_shape",
    "flower_color", "fruit_shape", "fruit_color", "roots", "habit", "sprout", "signature",
)  # fmt: skip


def _row(values):
    row = dict(zip(_FIELDS, values, strict=True))
    row["root_type"], row["root_depth"], row["root_spread"] = row.pop("roots")
    return row


ROWS = tuple(_row(r) for r in _TABLE)
