"""Public read-only catalog and glossary pages."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET

from .models import GlossaryTerm, PairRelation, Plant
from .pests import pests_for

MONTHS = (
    _("ene"),
    _("feb"),
    _("mar"),
    _("abr"),
    _("may"),
    _("jun"),
    _("jul"),
    _("ago"),
    _("sep"),
    _("oct"),
    _("nov"),
    _("dic"),
)


# `riego` says "poco" up to this score (templatetags/catalog_extras.py).
WATER_LOW_MAX = 3


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true"


@require_GET
def catalog_index(request):
    """Searchable list of every species, filtered by kind."""
    q = request.GET.get("q", "").strip()
    kind = request.GET.get("kind", "")
    plants = Plant.objects.all()
    if kind in (Plant.Kind.GARDEN, Plant.Kind.HARVEST):
        plants = plants.filter(kind=kind)
    else:
        kind = ""
    if q:
        plants = plants.filter(
            Q(name__icontains=q)
            | Q(name_en__icontains=q)
            | Q(scientific_name__icontains=q)
            | Q(family__icontains=q)
        )
    sun = request.GET.get("sol", "")
    if sun == "sol":
        plants = plants.filter(sun=Plant.Sun.FULL)
    elif sun == "sombra":
        plants = plants.exclude(sun=Plant.Sun.FULL)
    else:
        sun = ""
    dry, no_toxic = request.GET.get("riego") == "poco", request.GET.get("toxicas") == "no"
    if dry:
        plants = plants.filter(water__lte=WATER_LOW_MAX)
    if no_toxic:
        # any note counts: a tomato is food, but its leaves are not
        plants = plants.filter(toxic_people=False, toxic_pets=False, toxicity_note="")
    context = {
        "plants": plants,
        "q": q,
        "kind": kind,
        "sun": sun,
        "dry": dry,
        "no_toxic": no_toxic,
        "filtered": bool(q or kind or sun or dry or no_toxic),
    }
    if _is_htmx(request):
        return render(request, "catalog/_plant_list.html", context)
    return render(request, "catalog/index.html", context)


def _hours(h):
    return f"{h:g}".replace(".", ",")


def _meters(cm):
    return f"{cm / 100:g}".replace(".", ",")


def _v4_notes(plant):
    """demo-v4 plain-language lines for the sheet: sun hours, roots that
    hold back neighbours, roots near walls (None where there is no data)."""
    accusative = "Plantalo" if plant.g == Plant.Gender.M else "Plantala"
    sun = None
    if plant.sun_hours_min is not None and plant.sun_hours_ideal is not None:
        sun = _("Al menos %(min)s h de sol directo; ideal %(ideal)s h.") % {
            "min": _hours(plant.sun_hours_min),
            "ideal": _hours(plant.sun_hours_ideal),
        }
    roots = []
    if plant.allelopathy_radius_cm:
        names = list(
            Plant.objects.filter(allelopathy_sensitive=True)
            .exclude(pk=plant.pk)
            .values_list("name", flat=True)
        )
        roots.append(
            _(
                "Sus raíces sueltan una sustancia que frena el crecimiento de plantas "
                "cercanas como %(names)s (no las vuelve tóxicas para comer). Ponelas a "
                "más de %(reach)s m del tronco o en maceta, y no uses hojas de %(self)s "
                "como mantillo."
            )
            % {
                "names": ", ".join(n.lower() for n in names),
                "reach": _meters(plant.allelopathy_radius_cm),
                "self": plant.name.lower(),
            }
        )
    if plant.allelopathy_sensitive:
        roots.append(
            _(
                "Cerca de un nogal crece mal: sus raíces sueltan una sustancia que %(pron)s "
                "frena. Mejor lejos de su copa, o en maceta."
            )
            % {"pron": "lo" if plant.g == Plant.Gender.M else "la"}
        )
    if plant.keep_from_walls_cm:
        roots.append(
            _(
                "Sus raíces buscan agua y pueden levantar pisos o meterse en caños con "
                "pérdidas. %(acc)s a más de %(dist)s m de paredes y caños."
            )
            % {"acc": accusative, "dist": _meters(plant.keep_from_walls_cm)}
        )
    return {"sun_hours_text": sun, "root_notes": roots}


@require_GET
def plant_detail(request, slug):
    """A plant sheet like the prototype's: facts, roots, sowing and pairs."""
    plant = get_object_or_404(Plant, slug=slug)
    relations = [
        (rel, rel.other(plant))
        for rel in PairRelation.objects.filter(Q(plant_a=plant) | Q(plant_b=plant))
        .select_related("plant_a", "plant_b")
        .order_by("kind")
    ]
    ph_text = f"pH {str(plant.ph_min).replace('.', ',')}–{str(plant.ph_max).replace('.', ',')}"
    return render(
        request,
        "catalog/plant_detail.html",
        {
            "plant": plant,
            "relations": relations,
            "ph_text": ph_text,
            "sowing_labels": [str(MONTHS[m - 1]) for m in plant.sowing_months],
            "year": [(str(m)[:1], n in plant.sowing_months) for n, m in enumerate(MONTHS, 1)],
            "hero_stage": plant.art_stage,
            "pests": pests_for(plant),
            **_v4_notes(plant),
        },
    )


@require_GET
def glossary_index(request):
    """A–Z glossary with category chips and HTMX search."""
    q = request.GET.get("q", "").strip()
    category = request.GET.get("cat", "")
    terms = GlossaryTerm.objects.all()
    if category in GlossaryTerm.Category.values:
        terms = terms.filter(category=category)
    else:
        category = ""
    if q:
        terms = terms.filter(Q(term__icontains=q) | Q(aliases__icontains=q))
    groups = {}
    for term in terms:
        groups.setdefault(term.term[0].upper(), []).append(term)
    context = {
        "groups": sorted(groups.items()),
        "q": q,
        "category": category,
        "categories": GlossaryTerm.Category.choices,
    }
    if _is_htmx(request):
        return render(request, "catalog/_term_list.html", context)
    return render(request, "catalog/glossary_index.html", context)


@require_GET
def glossary_detail(request, slug):
    """One glossary term with its related terms and plants."""
    term = get_object_or_404(GlossaryTerm, slug=slug)
    return render(request, "catalog/glossary_detail.html", {"term": term})
