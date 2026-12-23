"""Growth-stage heuristic for the plant sheet's growth strip (S4).

The strip shows brote → crecimiento → flor → cosecha/madurez (saphi_art's
STAGES). The current stage is derived from ``planted_at`` and the catalog's
days-to-harvest or lifecycle — a deliberately simple heuristic, documented
here so it can be tuned later:

- No ``planted_at`` → the last stage: placements are drawn at adult size,
  so without a sowing date we show them as mature.
- Plants with days-to-harvest (crops): progress toward the *earliest*
  harvest day — under 25% is brote, under 65% crecimiento, under 100% flor,
  and from the first harvest day on it's fruto ("Cosecha").
- Other plants (ornamentals, perennials): fixed age thresholds — under
  15 days brote, under 60 crecimiento, under 180 flor, then fruto
  ("Madurez"). Bloom timing per species is out of scope.

``growth_outlook`` (demo-v5, S3) answers the beginner's "it is small now,
how big will it get and when?": the plan always draws the adult footprint,
so the sheet says how long until the plant fills it and the plan draws a
smaller "today" outline inside it. Adult is reached at the first harvest
day (crops), after ``years_to_adult`` (trees) or at the same 180-day
"madurez" threshold as above (other plants).
"""

import math
from datetime import date, timedelta

from django.utils import timezone

from apps.catalog.models import Plant

# Perennial/ornamental age thresholds in days: (max_age_exclusive, stage).
_PERENNIAL_STAGES = ((15, "brote"), (60, "crecimiento"), (180, "flor"))


def growth_stage(plant: Plant, planted_at: date | None, today: date | None = None) -> str:
    """Return the current stage key (brote/crecimiento/flor/fruto)."""
    if planted_at is None:
        return "fruto"
    today = today or timezone.localdate()
    age = max((today - planted_at).days, 0)
    if plant.days_to_harvest_min:
        progress = age / plant.days_to_harvest_min
        if progress >= 1:
            return "fruto"
        if progress >= 0.65:
            return "flor"
        if progress >= 0.25:
            return "crecimiento"
        return "brote"
    for max_age, stage in _PERENNIAL_STAGES:
        if age < max_age:
            return stage
    return "fruto"


def current_stage(pl, today: date | None = None) -> str:
    """What the plan draws: the stage its owner set, else the estimate."""
    return pl.stage or growth_stage(pl.plant, pl.planted_at, today=today)


# Size on the plan for a stage set by eye, as a share of the adult footprint.
STAGE_SCALE = {"brote": 0.35, "crecimiento": 0.6, "flor": 0.85, "fruto": None}

# Usual share of the time to adult spent in each stage (the crop thresholds
# above: 25 / 65 / 100 %), and the stage that follows it.
_STAGE_SHARE = {
    "brote": (0.25, "crecimiento"),
    "crecimiento": (0.40, "flor"),
    "flor": (0.35, "fruto"),
}


def next_stage_due(pl, today: date | None = None) -> str | None:
    """The stage to suggest once the owner's own mark has sat longer than
    that stage usually lasts. Never moves the plant: the owner decides."""
    if pl.stage not in _STAGE_SHARE or not pl.stage_set_at:
        return None
    share, following = _STAGE_SHARE[pl.stage]
    plant = pl.plant
    total = (
        plant.years_to_adult * 365
        if plant.years_to_adult
        else plant.days_to_harvest_min or _PERENNIAL_ADULT_DAYS
    )
    today = today or timezone.localdate()
    due = pl.stage_set_at + timedelta(days=math.ceil(total * share))
    return following if today >= due else None


# Same as the last perennial threshold: from here growth_stage says "madurez".
_PERENNIAL_ADULT_DAYS = _PERENNIAL_STAGES[-1][0]


def _left(n: int, one: str, many: str) -> str:
    return f"~{n} {one if n == 1 else many}"


def growth_outlook(plant: Plant, planted_at: date | None, today: date | None = None) -> dict | None:
    """How far the plant is toward the adult size the plan draws.

    Returns ``{"now": fraction or None, "label": plain Spanish}``, or None
    when there is nothing honest to say (no date and no data). ``now`` is
    the share of the time to adult already gone (0-1), None without a
    sowing date.
    """
    g = "o" if plant.g == Plant.Gender.M else "a"
    years = plant.years_to_adult
    if years:
        target_days = years * 365
    elif plant.days_to_harvest_min:
        target_days = plant.days_to_harvest_min
    else:
        target_days = None

    if planted_at is None:
        if years:
            return {"now": None, "label": f"Tarda unos {years} años en llegar a este tamaño."}
        if target_days:
            return {
                "now": None,
                "label": (f"Llega a este tamaño unos {target_days} días después de sembrarl{g}."),
            }
        return None

    target_days = target_days or _PERENNIAL_ADULT_DAYS
    today = today or timezone.localdate()
    age = max((today - planted_at).days, 0)
    if age >= target_days:
        return {"now": 1.0, "label": f"Ya está adult{g}"}
    left_days = target_days - age
    if years:
        left = _left(math.ceil(left_days / 365), "año", "años")
    else:
        left = _left(left_days, "día", "días")
    return {"now": age / target_days, "label": f"Hoy chic{g} → adult{g} en {left}"}


def is_ready(pl, today: date | None = None) -> bool:
    """A crop to pick today: its owner says so, or its date is in the window.
    A crop without a date is drawn grown but nobody knows, so it is not."""
    if pl.plant.kind != Plant.Kind.HARVEST:
        return False
    if pl.stage:
        return pl.stage == "fruto"
    first, last = pl.plant.days_to_harvest_min, pl.plant.days_to_harvest_max
    if not (pl.planted_at and first and last):
        return False
    return first <= ((today or timezone.localdate()) - pl.planted_at).days <= last


def size_now(pl, today: date | None = None) -> float | None:
    """Share of the adult footprint a placement has today, None = all of it
    (grown, or nothing to tell its age by). Its owner's stage wins."""
    if pl.stage:
        return STAGE_SCALE[pl.stage]
    o = growth_outlook(pl.plant, pl.planted_at, today=today)
    if not o or o["now"] is None or o["now"] >= 1:
        return None
    return round(o["now"], 2)
