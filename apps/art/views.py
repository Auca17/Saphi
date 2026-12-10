"""Staff-only art gallery: a contact sheet of every species × stage."""

from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.views.decorators.http import require_GET

from saphi_art import CONFUSABLE_GROUPS, get_species, species_keys
from saphi_art.descriptors import STAGES


@require_GET
@staff_member_required
def gallery(request):
    species = [{"key": k, "sp": get_species(k)} for k in species_keys()]
    pairs = [[{"key": k, "sp": get_species(k)} for k in group] for group in CONFUSABLE_GROUPS]
    return render(
        request,
        "art/gallery.html",
        {"species": species, "stages": STAGES, "pairs": pairs},
    )
