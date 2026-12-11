"""Harvest timeline math (H2 / PRD CR-11).

Per placement: planted_at → expected first-harvest window (catalog
``days_to_harvest_min``/``_max``) → logged harvests. The track is scaled
0 = planting day, 100 = latest expected day; positions are percentages
the template places on a single CSS bar.

Honesty rules: a missing ``planted_at`` renders an inline ask instead of
a guessed bar; a species with no catalog estimate says so instead of
inventing a window.
"""

from datetime import date

from django.utils import timezone

from saphi_art.descriptors import SPECIES

from .models import HarvestEntry, Space

# Southern-hemisphere season starts (Mendoza). "Esta temporada" in the
# per-space summary means "since the current season's first day".
# Season start month -> (month, day) it begins.
_SEASON_STARTS = {3: (3, 1), 6: (6, 1), 9: (9, 1), 12: (12, 1)}


def season_start(today: date) -> date:
    """First day of the current southern-hemisphere season."""
    if today.month <= 2:  # summer continues from December
        return date(today.year - 1, 12, 1)
    month, day = _SEASON_STARTS[max(m for m in _SEASON_STARTS if m <= today.month)]
    return date(today.year, month, day)


def _pct(part: float, whole: float) -> float:
    if whole <= 0:
        return 0.0
    return max(0.0, min(100.0, part / whole * 100))


def timeline_rows(space: Space, today: date | None = None) -> list[dict]:
    """One row per placement: everything the template needs to draw the
    bar, the window band, the today marker and the harvest dots."""
    today = today or timezone.localdate()
    rows = []
    for pl in space.placements.select_related("plant").prefetch_related("harvests"):
        plant = pl.plant
        row = {
            "uid": pl.pk,
            "name": plant.name,
            "sci": plant.scientific_name,
            "g": plant.g,
            "count": pl.count if pl.count is not None else plant.default_count,
            "color": plant.color,
            "art_key": plant.art_key,
            "has_art": plant.art_key in SPECIES,
            "harvest_count": len(pl.harvests.all()),
            "in_window": False,
            "past_window": False,
            "ask_date": False,
            "no_estimate": False,
        }
        if pl.planted_at is None:
            row["ask_date"] = True
            rows.append(row)
            continue
        dmin, dmax = plant.days_to_harvest_min, plant.days_to_harvest_max
        if not dmin or not dmax:
            row["no_estimate"] = True
            rows.append(row)
            continue
        age = max((today - pl.planted_at).days, 0)
        row.update(
            {
                "planted": pl.planted_at,
                "age": age,
                "days_min": dmin,
                "days_max": dmax,
                "window_start_pct": _pct(dmin, dmax),
                "window_width_pct": _pct(dmax - dmin, dmax),
                "today_pct": _pct(age, dmax),
                "in_window": dmin <= age <= dmax,
                "past_window": age > dmax,
                "days_left": dmin - age,
                "entries": [
                    {
                        "date": e.date,
                        "pct": _pct((e.date - pl.planted_at).days, dmax),
                    }
                    for e in sorted(pl.harvests.all(), key=lambda e: e.date)
                ],
            }
        )
        rows.append(row)

    # Ready/overdue first, then closest to the window, then the rows that
    # need data (a missing date is more actionable than a missing catalog
    # estimate, so it sorts before no_estimate via the False < True key).
    def order(r):
        if r["ask_date"] or r["no_estimate"]:
            return (1, r["name"])
        return (0, -r["in_window"], -r["past_window"], r["days_left"])

    return sorted(rows, key=order)


def _fmt_amount(value) -> str:
    """es-AR decimal: 2.5 -> '2,5'; 4 -> '4'."""
    text = f"{float(value):g}".replace(".", ",")
    return text


def harvest_summary(space: Space, today: date | None = None) -> list[dict]:
    """'Cosechas' per space: totals per species and unit for entries in
    the current season. Entries without an amount can't be summed — they
    are counted honestly as unquantified logs."""
    today = today or timezone.localdate()
    since = season_start(today)
    totals: dict[int, dict] = {}
    entries = (
        HarvestEntry.objects.filter(placement__space=space, date__gte=since)
        .select_related("placement__plant")
        .order_by("placement__plant__name")
    )
    for e in entries:
        plant = e.placement.plant
        slot = totals.setdefault(
            plant.pk, {"plant": plant, "name": plant.name, "parts": {}, "uncounted": 0}
        )
        if e.amount is None:
            slot["uncounted"] += 1
        else:
            slot["parts"][e.unit] = slot["parts"].get(e.unit, 0) + float(e.amount)
    out = []
    for slot in totals.values():
        parts = [
            f"{_fmt_amount(total)} {unit}"
            for unit, total in sorted(slot["parts"].items(), key=lambda kv: kv[0])
        ]
        out.append({**slot, "parts": parts})
    return out
