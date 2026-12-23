"""HTML views: the tab pages (Jardín/Cosecha lists), space creation and
the sandbox page itself. JSON lives in api.py."""

from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, prefetch_related_objects
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.models import Zone
from apps.catalog.models import Plant
from apps.catalog.rules_adapter import all_pair_specs
from apps.catalog.sowing import sowable

from . import care, engine
from .example import GARDEN_NAME, HARVEST_NAME, seed_example
from .harvests import clean_harvest, harvests_by_month, recent_harvests
from .miniplan import mini_plan_svg
from .models import CareTaskState, HarvestEntry, Placement, Space
from .serializers import space_state
from .timeline import (
    add_months,
    harvest_calendar,
    harvest_summary,
    next_harvests,
    timeline_rows,
)
from .validation import HINT_DEPTH, HINT_SIDE, SHAPE_CORNERS, corner_cut, space_form

_KIND_META = {
    Space.Kind.GARDEN: {"nav": "jardin", "title": _("Jardín"), "example": GARDEN_NAME},
    Space.Kind.HARVEST: {"nav": "cosecha", "title": _("Cosecha"), "example": HARVEST_NAME},
}


def space_list(request, kind, form=None, status=200, harvest_form=None):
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
    prefetch_related_objects(spaces, "shades", "zones")
    pairs = all_pair_specs() if spaces else []
    for s in spaces:
        s.user = request.user
        s.preview = mini_plan_svg(s, s.placements.all())
        found = engine.issue_objects(s, placements=s.placements.all(), pairs=pairs)
        s.to_review = sum(1 for i in found if i.severity != "good")
    context = {
        "nav_active": meta["nav"],
        "page_title": meta["title"],
        "kind": kind,
        "spaces": spaces,
        "today": timezone.localdate(),
        "example_name": meta["example"],
        "form": form or {"values": {}, "errors": {}},
        "hint_side": HINT_SIDE,
        "hint_depth": HINT_DEPTH,
        "corners": SHAPE_CORNERS.items(),
    }
    if kind == Space.Kind.HARVEST:
        context |= _harvest_context(request, spaces, harvest_form)
        return render(request, "spaces/cosecha.html", context, status=status)
    context |= {
        "plant_total": sum(s.plant_count for s in spaces),
        "review_total": sum(s.to_review for s in spaces),
        "area_total": sum(s.area_m2 for s in spaces),
    }
    return render(request, "spaces/jardin.html", context, status=status)


def _calendar_start(value, today) -> date:
    """?desde=2027-01, held within a year of today; anything else is now."""
    now = today.replace(day=1)
    try:
        start = date.fromisoformat(f"{value}-01")
    except ValueError:
        return now
    return min(max(start, add_months(now, -12)), add_months(now, 12))


def _harvest_context(request, spaces, harvest_form) -> dict:
    today = timezone.localdate()
    timelines = [
        {"space": s, "rows": timeline_rows(s, today), "summary": harvest_summary(s, today)}
        for s in spaces
    ]
    # a missing date is asked once, in the notice above the spaces
    asks = [{**r, "space": t["space"]} for t in timelines for r in t["rows"] if r["ask_date"]]
    return {
        "timelines": timelines,
        "asks": asks,
        "asks_open": "fechas" in request.GET,
        "upcoming": next_harvests(timelines),
        "crop_total": sum(len(t["rows"]) for t in timelines),
        "ready_total": sum(1 for t in timelines for r in t["rows"] if r["in_window"]),
        "calendar": harvest_calendar(
            timelines, _calendar_start(request.GET.get("desde", ""), today), today
        ),
        "recent": recent_harvests(request.user),
        "by_month": harvests_by_month(request.user, today),
        "sow": sowable(today.month, Plant.Kind.HARVEST)[:6] if spaces else [],
        "units": HarvestEntry.Unit.choices,
        "harvest_form": harvest_form or {"values": {}, "errors": {}},
    }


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
    """The Cosecha notice: several planting dates in one save. "Todas el
    mismo día" fills the rows left blank, otherwise they are skipped; one
    bad date saves nothing."""
    days = {}
    same = request.POST.get("same")
    same_day = _past_date(same) if same else None
    if same and same_day is None:
        return HttpResponseBadRequest("date")
    for key, value in request.POST.items():
        prefix, _sep, pid = key.partition("date-")
        if prefix or not pid.isdecimal() or len(pid) > 18 or not (value or same_day):
            continue
        day = _past_date(value) if value else same_day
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
def harvest_note(request):
    """'Anotar cosecha' on the Cosecha page: the same entry the plant sheet
    logs, without opening the plan."""
    values = request.POST.dict()
    amount = values.get("amount", "").strip().replace(",", ".")
    try:
        amount = float(amount) if amount else ""
    except ValueError:
        pass  # clean_harvest says it is not a number
    entry, errors = clean_harvest({**values, "amount": amount})
    crop = values.get("crop", "")
    placement = (
        Placement.objects.filter(
            pk=crop, space__user=request.user, space__kind=Space.Kind.HARVEST
        ).first()
        if crop.isdecimal() and len(crop) <= 18
        else None
    )
    if placement is None:
        errors["crop"] = _("Elegí qué cosechaste.")
    if errors:
        return space_list(
            request,
            Space.Kind.HARVEST,
            harvest_form={"values": values, "errors": errors},
            status=400,
        )
    HarvestEntry.objects.create(placement=placement, **entry)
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
    corner = request.POST.get("corner")
    if request.POST.get("shape") == "l" and corner in SHAPE_CORNERS:
        space.zones.create(**corner_cut(corner, space.width_cm, space.length_cm))
    return redirect("sandbox", pk=space.pk)


@login_required
@require_POST
def space_example(request, kind):
    if kind not in _KIND_META:
        return HttpResponseBadRequest("kind")
    space = seed_example(request.user, kind)
    return redirect("sandbox", pk=space.pk)


@login_required
def plant_add(request, slug):
    """ "Agregar" in the catalog: opens the plan that takes this plant, or asks
    which one. Nothing is stored here; the plan adds it (?plantar=)."""
    plant = get_object_or_404(Plant, slug=slug)
    spaces = list(
        request.user.spaces.filter(kind=plant.kind)
        .order_by("created_at")
        .prefetch_related("placements__plant", "zones")
    )
    if len(spaces) == 1:
        return redirect(f"{reverse('sandbox', args=[spaces[0].pk])}?plantar={plant.slug}")
    for s in spaces:
        s.preview = mini_plan_svg(s, s.placements.all())
    return render(
        request,
        "catalog/add.html",
        {"plant": plant, "spaces": spaces, "tab": _KIND_META[plant.kind]["nav"]},
    )


@login_required
def sandbox(request, pk):
    space = get_object_or_404(Space.objects.select_related("user"), pk=pk, user=request.user)
    return render(
        request,
        "spaces/sandbox.html",
        {
            "nav_active": _KIND_META[space.kind]["nav"],
            "space": space,
            "state": {
                **space_state(space),
                # the sun map asks where the plot is
                "place": {
                    "zone": request.user.zone or "",
                    "zones": Zone.choices,
                    "action": reverse("weather-set-zone"),
                },
            },
            "show_coach": request.user.coach_mark or "tutorial" in request.GET,
        },
    )
