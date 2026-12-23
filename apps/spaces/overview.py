"""The garden at a glance for the desktop Inicio: how grown the plants are and
how often they ask for water. It only counts what the plans and the catalog
already say; there are no readings behind it."""

from collections import Counter

from django.utils.translation import gettext as _

from .growth import current_stage


def _parts(counts: Counter, labels) -> list[dict]:
    """Every step in order, also the empty ones; `step` picks its tone."""
    return [{"label": label, "n": counts[key], "step": key} for key, label in labels]


def garden_overview(spaces) -> dict | None:
    """Counts over spaces loaded with placements + plants; None without plants."""
    placed = [pl for s in spaces for pl in s.placements.all()]
    if not placed:
        return None
    stages = Counter(current_stage(pl) for pl in placed)
    # same thresholds as the `riego` tag
    water = Counter(
        "high" if pl.plant.water >= 7 else "mid" if pl.plant.water >= 4 else "low" for pl in placed
    )
    return {
        "total": len(placed),
        "stages": _parts(
            stages,
            [
                ("brote", _("Brote")),
                ("crecimiento", _("Creciendo")),
                ("flor", _("En flor")),
                ("fruto", _("Maduras")),
            ],
        ),
        "water": _parts(water, [("low", _("Poco")), ("mid", _("Medio")), ("high", _("Seguido"))]),
    }
