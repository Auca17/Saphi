"""Common pests per plant: how to recognize them and what to do.

Curated data for the plant sheet, kept in code because it is copy, not
something users or the rules engine query. Two rules for editing it:

* A plant lists a pest only when its source page names it as a host. A
  plant without a source has no entry, and its sheet shows no section.
* Steps go from the gentlest up and never name a brand, a dose or a home
  recipe with nicotine. Stubborn cases go to the nursery (see the template).
* `product` names a type or active ingredient the pest's source recommends
  for home gardens, so the reader can ask for it. The template adds what
  holds for all: only "Línea Jardín" products, the ones SENASA registers
  for home use (Res. 871/2010, argentina.gob.ar/senasa), and the label.
"""

from dataclasses import dataclass

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

UC_IPM = "https://ipm.ucanr.edu/home-and-landscape/"


@dataclass(frozen=True)
class Pest:
    name: Promise
    signs: Promise
    steps: tuple[Promise, ...]
    product: Promise  # what to ask for at the shop: a type or active ingredient
    sources: tuple[str, ...]


PESTS = {
    "pulgones": Pest(
        name=_("Pulgones"),
        signs=_(
            "Bichitos blandos verdes, negros o amarillos, amontonados en los brotes tiernos. "
            "Las hojas se enrulan y quedan pegajosas, y suelen aparecer hormigas."
        ),
        steps=(
            _("Sacalos con un chorro fuerte de agua, si la planta es firme."),
            _("Cortá los brotes muy atacados y no te pases con el abono."),
            _("Si siguen, jabón potásico: solo mata lo que moja, así que cubrí bien la planta."),
        ),
        product=_(
            "Jabón potásico o aceite de neem. Solo matan al bicho que mojan, así que quizás tengas "
            "que repetir."
        ),
        sources=(UC_IPM + "aphids/",),
    ),
    "aranuela": Pest(
        name=_("Arañuela"),
        signs=_(
            "Puntitos claros en las hojas, que después se ponen amarillas o bronceadas. "
            "Del lado de abajo hay telitas finas y puntos que se mueven."
        ),
        steps=(
            _("Regá parejo: ataca más con calor, polvo y falta de agua."),
            _("Mojá las hojas del lado de abajo una vez por día."),
            _("Si sigue, jabón potásico del lado de abajo de las hojas."),
        ),
        product=_(
            "Jabón potásico o aceite de neem, del lado de abajo de las hojas. Evitá los "
            "piretroides: suelen empeorarla."
        ),
        sources=(UC_IPM + "spider-mites/",),
    ),
    "mosca-blanca": Pest(
        name=_("Mosca blanca"),
        signs=_(
            "Mosquitas blancas que salen volando cuando movés la planta. "
            "Las hojas quedan amarillas y pegajosas."
        ),
        steps=(
            _("Sacá las hojas más atacadas y lavá la planta con un chorro de agua."),
            _("Colgá una trampa amarilla pegajosa cerca de la planta."),
            _("Si siguen, jabón potásico del lado de abajo de las hojas."),
        ),
        product=_(
            "Jabón potásico o aceite de neem, del lado de abajo. La bajan pero no la eliminan: "
            "sumá la trampa amarilla."
        ),
        sources=(UC_IPM + "whiteflies/",),
    ),
    "trips": Pest(
        name=_("Trips"),
        signs=_(
            "Manchas plateadas con puntitos negros en hojas o frutos, y brotes deformados. "
            "El bicho es finito y casi no se ve."
        ),
        steps=(
            _("Sacudí la planta sobre un papel blanco: si caen bichitos finitos, son trips."),
            _("Colgá una trampa pegajosa azul o amarilla."),
            _("No la riegues ni la abones de más: eso los favorece."),
        ),
        product=_(
            "Spinosad, el que mejor funciona. Nunca con la planta en flor, porque mata a las "
            "abejas."
        ),
        sources=(UC_IPM + "thrips/",),
    ),
    "minador": Pest(
        name=_("Minador de la hoja"),
        signs=_("Caminitos claros y retorcidos dibujados adentro de la hoja."),
        steps=(
            _("Cortá y tirá las hojas con caminitos. Casi nunca mata a la planta."),
            _("Mantené el riego parejo. Los insecticidas sirven poco: la larva está adentro."),
        ),
        product=_(
            "Casi nunca hace falta: el producto no llega a la larva. Alcanza con sacar las hojas."
        ),
        sources=(UC_IPM + "vegetable-leafminers/",),
    ),
    "babosas": Pest(
        name=_("Babosas y caracoles"),
        signs=_("Agujeros en las hojas de un día para el otro y rastros brillantes de baba."),
        steps=(
            _("Juntalos a mano de noche, cuando salen a comer."),
            _("Sacá maderas, macetas vacías y yuyos donde se esconden, y regá a la mañana."),
            _("Si usás un cebo, que sea de fosfato de hierro: el metaldehído envenena perros."),
        ),
        product=_("Cebo de fosfato de hierro. No uses metaldehído si hay perros en casa."),
        sources=(UC_IPM + "snails-and-slugs/",),
    ),
    "marandova": Pest(
        name=_("Marandová"),
        signs=_(
            "Una oruga verde muy grande, con un cuerno en la cola. "
            "Come hojas enteras y deja bolitas negras en el suelo."
        ),
        steps=(
            _("Buscala arriba de donde veas las bolitas y sacala a mano."),
            _("Si hay muchas chicas, Bacillus thuringiensis (Bt), un producto biológico."),
        ),
        product=_(
            "Bacillus thuringiensis (Bt) o spinosad. Sirven con las orugas chicas; a las grandes, "
            "sacalas a mano."
        ),
        sources=(UC_IPM + "hornworms/",),
    ),
    "cochinillas": Pest(
        name=_("Cochinillas"),
        signs=_(
            "Costritas o motitas quietas, a veces como algodón, pegadas a ramas y hojas. "
            "Dejan una melaza pegajosa que después se pone negra."
        ),
        steps=(
            _("Si son pocas, sacalas a mano o cortá la rama atacada."),
            _("Mantené el riego parejo: una planta sana aguanta unas cuantas."),
        ),
        product=_(
            "Aceite hortícola, cuando la planta está sin hojas o cuando las crías recién nacen y "
            "caminan."
        ),
        sources=(UC_IPM + "scales/", UC_IPM + "mealybugs/"),
    ),
    "carpocapsa": Pest(
        name=_("Carpocapsa"),
        signs=_("Un gusano adentro de la nuez, y un agujerito con aserrín marrón afuera."),
        steps=(
            _("Sacá los frutos picados del árbol cada una o dos semanas."),
            _("Juntá los que caen apenas caen: ahí adentro sigue el gusano."),
        ),
        product=_(
            "Virus de la granulosis (un producto biológico) o spinosad. Solo sirven justo cuando "
            "nacen los gusanos: preguntá la fecha en tu zona."
        ),
        sources=(
            UC_IPM + "codling-moth/",
            "https://www.argentina.gob.ar/noticias/control-sustentable-de-carpocapsa-en-nogales",
        ),
    ),
    "polilla-vid": Pest(
        name=_("Polilla de la vid"),
        signs=_("Hilos de seda que unen las flores del racimo, y granos picados o podridos."),
        steps=(
            _("Cosechá todos los racimos de tu parra: los que quedan colgados la esparcen."),
            _("Destruí ahí mismo los restos de cosecha y de poda."),
            _("Si la ves o sospechás, avisá al ISCAMEN, que la controla en Mendoza."),
        ),
        product=_("No la trates por tu cuenta: avisá al ISCAMEN y seguí lo que te indiquen."),
        sources=("https://www.mendoza.gov.ar/prensa/recomendaciones-sobre-polilla-de-la-vid/",),
    ),
    "torque": Pest(
        name=_("Torque"),
        signs=_("En primavera las hojas nuevas salen rojas, gruesas y arrugadas. Es un hongo."),
        steps=(
            _("Con las hojas ya enfermas no sirve curar: el árbol saca hojas nuevas con el calor."),
            _("Se previene en otoño, apenas caen las hojas, con un fungicida a base de cobre."),
        ),
        product=_(
            "Fungicida a base de cobre, una vez al año, cuando el árbol ya perdió las hojas."
        ),
        sources=(UC_IPM + "peach-leaf-curl/",),
    ),
}

# scientific name -> (UC IPM page listing its pests, pest keys: most useful first)
PLANT_PESTS = {
    "Solanum lycopersicum": ("tomato", ("marandova", "mosca-blanca", "pulgones")),
    "Capsicum annuum": ("peppers", ("pulgones", "trips", "mosca-blanca")),
    "Capsicum baccatum": ("peppers", ("pulgones", "trips", "mosca-blanca")),
    "Solanum melongena": ("eggplant", ("aranuela", "pulgones", "mosca-blanca")),
    "Solanum tuberosum": ("potato", ("pulgones", "mosca-blanca")),
    "Lactuca sativa": ("lettuce", ("babosas", "pulgones", "minador")),
    "Daucus carota subsp. sativus": ("carrot", ("pulgones", "mosca-blanca")),
    "Allium cepa": ("onions-and-garlic", ("trips", "minador")),
    "Allium sativum": ("onions-and-garlic", ("trips",)),
    "Cucurbita pepo": ("squash", ("pulgones", "aranuela", "mosca-blanca")),
    "Cucurbita maxima": ("pumpkins", ("pulgones", "aranuela", "mosca-blanca")),
    "Cucumis sativus": ("cucumber", ("aranuela", "pulgones", "mosca-blanca")),
    "Zea mays": ("corn", ("pulgones", "aranuela")),
    "Phaseolus vulgaris": ("beans", ("aranuela", "pulgones", "mosca-blanca")),
    "Pisum sativum": ("peas", ("pulgones", "minador")),
    "Beta vulgaris var. cicla": ("chard", ("minador", "pulgones", "babosas")),
    "Beta vulgaris": ("beet", ("minador", "pulgones", "babosas")),
    "Spinacia oleracea": ("spinach", ("minador", "pulgones", "babosas")),
    "Ocimum basilicum": ("basil", ("babosas", "pulgones", "mosca-blanca")),
    "Mentha spicata": ("mint", ("aranuela", "pulgones")),
    "Origanum vulgare": ("oregano", ("aranuela", "pulgones")),
    "Salvia rosmarinus": ("rosemary", ("aranuela", "pulgones")),
    "Lavandula angustifolia": ("lavender", ("aranuela", "mosca-blanca")),
    "Fragaria × ananassa": ("strawberry", ("babosas", "aranuela", "pulgones")),
    "Juglans regia": ("walnut", ("carpocapsa", "pulgones", "cochinillas")),
    "Prunus persica": ("peach-and-nectarine", ("torque", "pulgones", "cochinillas")),
    "Prunus armeniaca": ("apricot", ("pulgones", "cochinillas", "aranuela")),
    "Prunus domestica": ("plum-and-prune", ("pulgones", "cochinillas", "aranuela")),
    "Cydonia oblonga": ("quince", ("pulgones", "cochinillas")),
    "Ficus carica": ("fig", ("cochinillas", "aranuela")),
    "Punica granatum": ("pomegranate", ("cochinillas", "mosca-blanca")),
    "Olea europaea": ("olive", ("cochinillas",)),
    "Vitis vinifera": ("grape", ("polilla-vid", "cochinillas", "aranuela")),
    "Hydrangea macrophylla": ("hydrangea", ("pulgones", "aranuela", "cochinillas")),
    "Rhododendron simsii": ("azalea", ("aranuela", "pulgones")),
    "Platanus × hispanica": ("sycamore", ("cochinillas", "aranuela")),
    "Fraxinus excelsior": ("ash", ("pulgones", "cochinillas")),
    "Morus alba": ("mulberry", ("cochinillas", "mosca-blanca")),
    "Jacaranda mimosifolia": ("jacaranda", ("pulgones",)),
    "Melia azedarach": ("chinaberry", ("cochinillas",)),
    "Rosa × hybrida": ("rose", ("pulgones", "aranuela", "trips")),
    "Hibiscus rosa-sinensis": ("hibiscus", ("pulgones", "mosca-blanca", "cochinillas")),
    "Buxus sempervirens": ("boxwood", ("aranuela", "cochinillas", "mosca-blanca")),
    "Euonymus japonicus": ("euonymus", ("cochinillas", "pulgones")),
    "Robinia pseudoacacia": ("locust", ("cochinillas", "aranuela")),
}

# Second nursery round: the same table, with hosts named by the NC State
# Extension Plant Toolbox (https://plants.ces.ncsu.edu/plants/<page>/).
PLANT_PESTS |= {
    "Nerium oleander": ("ncsu:nerium-oleander", ("pulgones", "cochinillas")),
    "Pittosporum tobira": ("ncsu:pittosporum-tobira", ("pulgones", "cochinillas", "mosca-blanca")),
    "Gardenia jasminoides": ("ncsu:gardenia-jasminoides", ("mosca-blanca",)),
    "Euphorbia pulcherrima": (
        "ncsu:euphorbia-pulcherrima",
        ("mosca-blanca", "cochinillas", "aranuela"),
    ),
    "Salvia guaranitica": ("ncsu:salvia-guaranitica", ("mosca-blanca", "pulgones", "aranuela")),
    "Salvia splendens": ("ncsu:salvia-splendens", ("pulgones", "aranuela", "mosca-blanca")),
    "Tagetes patula": ("ncsu:tagetes-patula", ("aranuela", "trips")),
    "Coleus scutellarioides": (
        "ncsu:coleus-scutellarioides",
        ("pulgones", "mosca-blanca", "aranuela"),
    ),
    "Iresine herbstii": ("ncsu:iresine-herbstii", ("pulgones", "aranuela")),
    "Begonia × benariensis": ("ncsu:begonia", ("babosas", "mosca-blanca", "trips")),
    "Begonia × semperflorens-cultorum": ("ncsu:begonia-wax-types", ("cochinillas", "trips")),
    "Pelargonium × hortorum": ("ncsu:pelargonium-x-hybridum", ("aranuela", "cochinillas")),
    "Gazania rigens": ("ncsu:gazania-rigens", ("cochinillas", "pulgones")),
    "Arctotis × hybrida": ("ncsu:arctotis", ("pulgones", "aranuela", "minador")),
    "Farfugium japonicum": ("ncsu:farfugium-japonicum", ("babosas",)),
    "Asparagus aethiopicus": (
        "ncsu:asparagus-densiflorus-sprengeri-group",
        ("aranuela", "babosas", "pulgones"),
    ),
    "Zephyranthes candida": ("ncsu:zephyranthes-candida", ("babosas", "aranuela")),
    "Cymbidium sp.": ("ncsu:cymbidium", ("pulgones", "aranuela", "cochinillas")),
    "Petunia × hybrida": ("ncsu:petunia-x-hybrida", ("pulgones", "babosas")),
    "Lantana montevidensis": ("ncsu:lantana-montevidensis", ("mosca-blanca", "aranuela")),
    "Hedera helix": ("ncsu:hedera-helix", ("aranuela", "pulgones", "cochinillas")),
    "Pelargonium peltatum": ("ncsu:pelargonium-peltatum", ("aranuela", "cochinillas")),
    "Epipremnum aureum": ("ncsu:epipremnum-aureum", ("cochinillas",)),
    "Aloe vera": ("ncsu:aloe-vera", ("cochinillas", "pulgones")),
    "Dracaena trifasciata": ("ncsu:dracaena-trifasciata", ("cochinillas", "aranuela")),
    "Kalanchoe blossfeldiana": (
        "ncsu:kalanchoe-blossfeldiana",
        ("pulgones", "cochinillas", "aranuela"),
    ),
    "Euphorbia grandicornis": ("ncsu:euphorbia", ("cochinillas", "aranuela", "pulgones")),
    "Ficus benjamina": ("ncsu:ficus-benjamina", ("cochinillas", "aranuela", "trips")),
    "Ficus lyrata": ("ncsu:ficus-lyrata", ("cochinillas", "aranuela", "trips")),
    "Pachira aquatica": ("ncsu:pachira-aquatica", ("cochinillas", "pulgones")),
    "Picea pungens": ("ncsu:picea-pungens", ("aranuela", "pulgones", "cochinillas")),
    "Beaucarnea recurvata": ("ncsu:beaucarnea-recurvata", ("cochinillas", "aranuela")),
    "Strelitzia nicolai": ("ncsu:strelitzia-nicolai", ("cochinillas", "aranuela", "pulgones")),
    "Oxalis triangularis": ("ncsu:oxalis", ("pulgones", "minador", "aranuela")),
    "Phoenix roebelenii": ("ncsu:phoenix-roebelenii", ("cochinillas", "trips")),
}


def pests_for(plant) -> list[Pest]:
    """Pests to show on a plant's sheet; empty when nothing is sourced."""
    _page, keys = PLANT_PESTS.get(plant.scientific_name, ("", ()))
    return [PESTS[key] for key in keys]
