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
"""

from datetime import date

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
