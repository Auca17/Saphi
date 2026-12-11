"""Public read-only catalog and glossary pages."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET

from .models import GlossaryTerm, PairRelation, Plant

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
    context = {"plants": plants, "q": q, "kind": kind}
    if _is_htmx(request):
        return render(request, "catalog/_plant_list.html", context)
    return render(request, "catalog/index.html", context)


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
            # Harvest species hero at fruit; garden species at flower.
            "hero_stage": "fruto" if plant.kind == Plant.Kind.HARVEST else "flor",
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
        "letters": sorted(groups),
    }
    if _is_htmx(request):
        return render(request, "catalog/_term_list.html", context)
    return render(request, "catalog/glossary_index.html", context)


@require_GET
def glossary_detail(request, slug):
    """One glossary term with its related terms and plants."""
    term = get_object_or_404(GlossaryTerm, slug=slug)
    return render(request, "catalog/glossary_detail.html", {"term": term})
