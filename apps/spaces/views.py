"""HTML views: the tab pages (Jardín/Cosecha lists), space creation and
the sandbox page itself. JSON lives in api.py."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, prefetch_related_objects
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.catalog.rules_adapter import all_pair_specs

from . import care, engine
from .example import GARDEN_NAME, HARVEST_NAME, seed_example
from .miniplan import mini_plan_svg
from .models import CareTaskState, Placement, Space
from .serializers import space_state
from .timeline import harvest_summary, next_harvests, timeline_rows
from .validation import HINT_DEPTH, HINT_SIDE, space_form

_KIND_META = {
    Space.Kind.GARDEN: {"nav": "jardin", "title": _("Jardín"), "example": GARDEN_NAME},
    Space.Kind.HARVEST: {"nav": "cosecha", "title": _("Cosecha"), "example": HARVEST_NAME},
}


def space_list(request, kind, form=None, status=200):
    """Render one tab's space list; called from apps.core's jardin/cosecha.

    The Cosecha tab also renders the harvest timeline and the per-space
    'Cosechas' season summary for every harvest space (PRD CR-11).
    `form` carries a rejected 'Otro espacio' post back into the page
    (values + per-field errors) so the problem shows inline."""
    meta = _KIND_META[kind]
    spaces = list(
        request.user.spaces.filter(kind=kind)
        .annotate(plant_count=Count("placements"))
        .prefetch_related("placements__plant")
    )
    prefetch_related_objects(spaces, "shades")
    pairs = all_pair_specs() if spaces else []
    for s in spaces:
        s.user = request.user
        s.preview = mini_plan_svg(s, s.placements.all())
        found = engine.issue_objects(s, placements=s.placements.all(), pairs=pairs)
        s.to_review = sum(1 for i in found if i.severity != "good")
    timelines, asks, upcoming = None, [], []
    if kind == Space.Kind.HARVEST:
        timelines = [
            {
                "space": s,
                "rows": timeline_rows(s),
                "summary": harvest_summary(s),
            }
            for s in spaces
        ]
        for t in timelines:
            # a missing date is asked once, in the notice above the spaces
            asks += [{**r, "space": t["space"]} for r in t["rows"] if r["ask_date"]]
            t["rows"] = [r for r in t["rows"] if not r["ask_date"]]
        timelines = [t for t in timelines if t["rows"] or t["summary"]]
        upcoming = next_harvests(timelines)
    return render(
        request,
        "spaces/space_list.html",
        {
            "nav_active": meta["nav"],
            "page_title": meta["title"],
            "kind": kind,
            "spaces": spaces,
            "timelines": timelines,
            "asks": asks,
            "upcoming": upcoming,
            "today": timezone.localdate(),
            "example_name": meta["example"],
            "form": form or {"values": {}, "errors": {}},
            "hint_side": HINT_SIDE,
            "hint_depth": HINT_DEPTH,
        },
        status=status,
    )


def _past_date(value):
    """A real calendar date up to today, else None."""
    try:
        day = parse_date(value)
    except ValueError:  # well formed but impossible, like 2026-02-31
        return None
    return day if day and day <= timezone.localdate() else None


@login_required
@require_POST
def placement_planted(request, pk, pid):
    """Inline '¿cuándo la plantaste?' on the timeline: sets planted_at so
    the window math has real input. Past dates only — no guessing."""
    space = get_object_or_404(Space, pk=pk, user=request.user)
    pl = get_object_or_404(space.placements, pk=pid)
    day = _past_date(request.POST.get("date", ""))
    if day is None:
        return HttpResponseBadRequest("date")
    pl.planted_at = day
    pl.save(update_fields=["planted_at", "updated_at"])
    return redirect("cosecha")


@login_required
@require_POST
def planted_dates(request):
    """The Cosecha notice: several planting dates in one save. Blank rows
    are skipped; one bad date saves nothing."""
    days = {}
    for key, value in request.POST.items():
        prefix, _sep, pid = key.partition("date-")
        if prefix or not pid.isdecimal() or len(pid) > 18 or not value:
            continue
        day = _past_date(value)
        if day is None:
            return HttpResponseBadRequest("date")
        days[int(pid)] = day
    with transaction.atomic():
        for pl in Placement.objects.filter(space__user=request.user, pk__in=days):
            pl.planted_at = days[pl.pk]
            pl.save(update_fields=["planted_at", "updated_at"])
    return redirect("cosecha")


@login_required
@require_POST
def task_done(request, key):
    """Flip a care task's check; HTMX swaps the row, else redirect."""
    task = care.find_task(request.user, key)
    if task is None:
        raise Http404
    state, _ = CareTaskState.objects.get_or_create(user=request.user, key=key)
    state.done_at = None if state.done_at else timezone.now()
    state.save(update_fields=["done_at"])
    if request.headers.get("HX-Request") == "true":
        return render(
            request, "spaces/_task_row.html", {"item": {**task, "done": not task["done"]}}
        )
    return redirect("inicio")


@login_required
@require_POST
def task_snooze(request, key):
    """Hide a care task for the rest of the day — not a resolution."""
    if care.find_task(request.user, key) is None:
        raise Http404
    CareTaskState.objects.update_or_create(
        user=request.user,
        key=key,
        defaults={"snoozed_until": timezone.localdate() + timedelta(days=1)},
    )
    if request.headers.get("HX-Request") == "true":
        return HttpResponse("")
    return redirect("inicio")


@login_required
@require_POST
def space_create(request):
    """Nuevo espacio: name + width x length in meters (form), cm stored."""
    kind = request.POST.get("kind")
    if kind not in _KIND_META:
        return HttpResponseBadRequest("kind")
    values, errors = space_form(request.POST)
    if errors:
        # Same page, same form, open, with the message under each bad
        # field — never a bare 400 body (S1).
        return space_list(
            request, kind, form={"values": request.POST, "errors": errors}, status=400
        )
    space = Space.objects.create(user=request.user, kind=kind, **values)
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
            "show_coach": request.user.coach_mark or "tutorial" in request.GET,
        },
    )
