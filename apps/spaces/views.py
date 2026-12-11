"""HTML views: the tab pages (Jardín/Cosecha lists), space creation and
the sandbox page itself. JSON lives in api.py."""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .example import GARDEN_NAME, HARVEST_NAME, seed_example
from .models import Space
from .serializers import space_state
from .timeline import harvest_summary, timeline_rows

_KIND_META = {
    Space.Kind.GARDEN: {"nav": "jardin", "title": _("Jardín"), "example": GARDEN_NAME},
    Space.Kind.HARVEST: {"nav": "cosecha", "title": _("Cosecha"), "example": HARVEST_NAME},
}


def space_list(request, kind):
    """Render one tab's space list; called from apps.core's jardin/cosecha.

    The Cosecha tab also renders the harvest timeline and the per-space
    'Cosechas' season summary for every harvest space (PRD CR-11)."""
    meta = _KIND_META[kind]
    spaces = list(request.user.spaces.filter(kind=kind))
    timelines = None
    if kind == Space.Kind.HARVEST:
        timelines = [
            {
                "space": s,
                "rows": timeline_rows(s),
                "summary": harvest_summary(s),
            }
            for s in spaces
        ]
    return render(
        request,
        "spaces/space_list.html",
        {
            "nav_active": meta["nav"],
            "page_title": meta["title"],
            "kind": kind,
            "spaces": spaces,
            "timelines": timelines,
            "today": timezone.localdate(),
            "example_name": meta["example"],
        },
    )


@login_required
@require_POST
def placement_planted(request, pk, pid):
    """Inline '¿cuándo la plantaste?' on the timeline: sets planted_at so
    the window math has real input. Past dates only — no guessing."""
    space = get_object_or_404(Space, pk=pk, user=request.user)
    pl = get_object_or_404(space.placements, pk=pid)
    day = parse_date(str(request.POST.get("date", "")))
    if day is None or day > timezone.localdate():
        return HttpResponseBadRequest("date")
    pl.planted_at = day
    pl.save(update_fields=["planted_at", "updated_at"])
    return redirect("cosecha")


@login_required
@require_POST
def space_create(request):
    """Nuevo espacio: name + width x length in meters (form), cm stored."""
    kind = request.POST.get("kind")
    if kind not in _KIND_META:
        return HttpResponseBadRequest("kind")
    name = request.POST.get("name", "").strip()[:60]
    try:
        width_cm = round(float(request.POST.get("w_m", "").replace(",", ".")) * 100)
        length_cm = round(float(request.POST.get("l_m", "").replace(",", ".")) * 100)
    except ValueError:
        return HttpResponseBadRequest("dimensions")
    if not name or not (30 <= width_cm <= 10000) or not (30 <= length_cm <= 10000):
        return HttpResponseBadRequest("invalid space")
    depth = request.POST.get("depth_cm", "").strip()
    orientation = request.POST.get("orientation")
    space = Space.objects.create(
        user=request.user,
        kind=kind,
        name=name,
        width_cm=width_cm,
        length_cm=length_cm,
        depth_cm=int(depth) if depth and depth.isdigit() and int(depth) <= 300 else None,
        orientation_deg=int(orientation) if orientation and orientation.isdigit() else 0,
    )
    return redirect("sandbox", pk=space.pk)


@login_required
@require_POST
def space_example(request, kind):
    if kind not in _KIND_META:
        return HttpResponseBadRequest("kind")
    space = seed_example(request.user, kind)
    return redirect("sandbox", pk=space.pk)


@login_required
def sandbox(request, pk):
    space = get_object_or_404(Space.objects.select_related("user"), pk=pk, user=request.user)
    return render(
        request,
        "spaces/sandbox.html",
        {
            "nav_active": _KIND_META[space.kind]["nav"],
            "space": space,
            "state": space_state(space),
            "show_coach": request.user.coach_mark,
        },
    )
