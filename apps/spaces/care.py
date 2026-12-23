"""Care tasks for the Inicio 'Hoy' list (H3 / PRD CR-2).

Honest tasks derived only from data the app already has: catalog sowing
months (southern hemisphere — all zones are Mendoza), placements missing
``planted_at``, plants whose owner-set stage has run its usual time, open
harvest windows and rule-engine issues left unresolved for a week. There are
no watering reminders: the app has no sensor and inventing a schedule would
be a lie (CR-8).
"""

from django.db.models import prefetch_related_objects
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.catalog.glosslink import GlossLinker
from apps.catalog.rules_adapter import all_pair_specs

from . import engine
from .growth import next_stage_due
from .models import CareTaskState, IssueSighting, Space
from .timeline import rows_once

# How long an issue sits before it becomes a task.
ISSUE_TASK_AFTER_DAYS = 7

_ROW_TEMPLATE = "spaces/_task_row.html"

_ICONS = {
    "plant": "i-leaf",
    "harvest": "i-basket",
    "issue": "i-alert",
    "stage": "i-sprout",
}

# Display order behind the dated weather precautions: ready-to-harvest
# first, then nagging issues and missing data. Sowing suggestions are
# not tasks — the "Sembrá en <mes>" carousel already covers them.
_KIND_ORDER = {"harvest": 0, "issue": 1, "stage": 2, "plant": 3}


def issue_key(issue: dict) -> str:
    """Stable id for a sighting: the engine dict's kind + placement pks."""
    return f"{issue['kind']}:{issue['a']}:{issue['b']}"


def record_sightings(space: Space, issues: list[dict], today=None) -> None:
    """Stamp the current issues on the space.

    Positive findings ("Buenos vecinos") are not actionable, so they are
    never sighted. A key that stops appearing is pruned — the issue was
    resolved and must not keep nagging.
    """
    today = today or timezone.localdate()
    current = {}
    for issue in issues:
        if issue["sev"] != "good":
            current[issue_key(issue)] = issue["type"]
    existing = {s.key: s for s in space.issue_sightings.filter(key__in=list(current))}
    new_rows, changed = [], []
    for key, type_label in current.items():
        sighting = existing.get(key)
        if sighting is None:
            new_rows.append(
                IssueSighting(
                    space=space,
                    key=key,
                    type_label=type_label,
                    first_seen=today,
                    last_seen=today,
                )
            )
        elif sighting.last_seen != today or sighting.type_label != type_label:
            sighting.type_label = type_label
            sighting.last_seen = today
            changed.append(sighting)
    if new_rows:
        IssueSighting.objects.bulk_create(new_rows, ignore_conflicts=True)
    if changed:
        IssueSighting.objects.bulk_update(changed, ["type_label", "last_seen"])
    seen = set(current)
    space.issue_sightings.exclude(key__in=seen).delete()


def _task(kind, key, short, meta, url, today):
    return {
        "kind": kind,
        "key": key,
        "icon": _ICONS[kind],
        "short": short,
        "meta": meta,
        "url": url,
        "date": today,
        "template": _ROW_TEMPLATE,
        "done": False,
    }


def user_spaces(user) -> list[Space]:
    """The user's spaces with placements + plants prefetched, newest
    edit first. Inicio loads this once and shares it between the care
    tasks and the space cards, so the cards cost no extra query."""
    return list(
        Space.objects.filter(user=user)
        .order_by("-updated_at")
        .prefetch_related("placements__plant")
    )


def _derive(user, today, spaces=None) -> list[dict]:
    """The raw task list, before done/snooze state is applied."""
    tasks = []
    if spaces is None:
        spaces = user_spaces(user)
    cosecha_url = reverse("cosecha")
    # The issue pass below reads each space's shades, owner, glossary and
    # pair table; load them once for every space instead of once per space.
    # Only kind/ids/type_label of the issues are used here, so one shared
    # glossary linker is safe (its link HTML is never shown).
    prefetch_related_objects(spaces, "shades", "zones")
    linker, pairs = GlossLinker(), all_pair_specs()
    undated = []
    for space in spaces:
        space.user = user
        for pl in space.placements.all():
            due = next_stage_due(pl, today)
            if due:
                tasks.append(
                    _task(
                        "stage",
                        # the date is part of the key: a new mark, a new task
                        f"stage-{pl.pk}-{pl.stage_set_at:%Y%m%d}",
                        _("¿%(name)s ya cambió de etapa?") % {"name": pl.plant.name},
                        _("Miral%(g)s y marcala en %(space)s")
                        % {"g": "o" if pl.plant.g == "m" else "a", "space": space.name},
                        f"{reverse('sandbox', args=[space.pk])}?planta={pl.pk}",
                        today,
                    )
                )
        if space.kind == Space.Kind.HARVEST:
            # Only harvest placements are asked for a date: Cosecha has the
            # form that takes them all in one save.
            undated += [(space, pl) for pl in space.placements.all() if pl.planted_at is None]
            for row in rows_once(space, today):
                if row["in_window"]:
                    tasks.append(
                        _task(
                            "harvest",
                            f"harvest-{row['uid']}",
                            _("%(name)s: lista para cosechar") % {"name": row["name"]},
                            space.name,
                            cosecha_url,
                            today,
                        )
                    )
        rs = engine.to_rules_space(space, space.placements.all())
        issues = engine.compute_issues(space, rs, linker=linker, pairs=pairs)
        space.to_review = sum(1 for i in issues if i["sev"] != "good")
        record_sightings(space, issues, today)
        for s in space.issue_sightings.all():
            days = (today - s.first_seen).days
            if days >= ISSUE_TASK_AFTER_DAYS:
                tasks.append(
                    _task(
                        "issue",
                        f"issue-{s.pk}",
                        ngettext(
                            "%(label)s: %(days)d día sin arreglar",
                            "%(label)s: %(days)d días sin arreglar",
                            days,
                        )
                        % {"label": s.type_label, "days": days},
                        space.name,
                        reverse("sandbox", args=[space.pk]),
                        today,
                    )
                )
    if undated:
        # one row however many are missing. Keyed by the newest of them, so
        # a crop added later asks again after this one was marked as done.
        space, pl = max(undated, key=lambda x: x[1].pk)
        if len(undated) == 1:
            short = _("¿Ya plantaste %(name)s?") % {"name": pl.plant.name}
            meta = _("Anotá la fecha en %(space)s") % {"space": space.name}
        else:
            short = _("Faltan %(n)d fechas de siembra") % {"n": len(undated)}
            meta = _("Cargalas todas juntas y te decimos cuándo cosechar")
        url = f"{cosecha_url}?fechas=1#fechas"
        tasks.append(_task("plant", f"plant-{pl.pk}", short, meta, url, today))
    return tasks


def care_tasks(user, today=None, spaces=None) -> list[dict]:
    """Derived tasks with done/snooze applied: snoozed rows drop out,
    done rows stay visible (struck through) like the weather checks.
    ``spaces`` reuses an already-loaded ``user_spaces(user)`` list."""
    today = today or timezone.localdate()
    tasks = _derive(user, today, spaces)
    states = {
        s.key: s for s in CareTaskState.objects.filter(user=user, key__in=[t["key"] for t in tasks])
    }
    out = []
    for task in tasks:
        state = states.get(task["key"])
        if state and state.snoozed_until and state.snoozed_until > today:
            continue
        task["done"] = bool(state and state.done_at)
        out.append(task)
    return sorted(out, key=lambda t: (_KIND_ORDER[t["kind"]], t["key"]))


def find_task(user, key, today=None) -> dict | None:
    """A currently-derived task by key, or None — 404 guard for the
    done/snooze endpoints so state rows can't be forged for arbitrary
    keys or other users' tasks."""
    return next((t for t in care_tasks(user, today) if t["key"] == key), None)
