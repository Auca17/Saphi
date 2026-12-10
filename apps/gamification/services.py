"""Profile math (M5): level points and the plant collection.

Everything here is computed from real user data — no stored progress.

Level formula (points):

    10 × spaces the user has
  +  2 × plants placed (placements across those spaces)
  + 15 × distinct species placed
  +  5 × weather precautions marked done
  +  1 × days with at least one space (calendar days since the earliest
       existing space was created, today included)

Level names and thresholds port the prototype: 0 Plantín, 60 Brote,
140 Cultivador, 240 Jardinero, 380 Paisajista, 600 Maestro jardinero.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from django.db.models import Min
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces.models import Placement
from apps.weather.models import PrecautionDone

# (threshold, name) — same ladder as the prototype's LEVELS.
LEVELS = (
    (0, "Plantín"),
    (60, "Brote"),
    (140, "Cultivador"),
    (240, "Jardinero"),
    (380, "Paisajista"),
    (600, "Maestro jardinero"),
)

POINTS_PER_SPACE = 10
POINTS_PER_PLACEMENT = 2
POINTS_PER_SPECIES = 15
POINTS_PER_PRECAUTION = 5
POINTS_PER_DAY = 1


def activity_stats(user, *, today=None) -> dict:
    """The five signals that feed the level formula."""
    today = today or timezone.localdate()
    spaces = user.spaces.all()
    first = spaces.aggregate(m=Min("created_at"))["m"]
    placements = Placement.objects.filter(space__user=user)
    return {
        "spaces": spaces.count(),
        "placements": placements.count(),
        "species": placements.values("plant").distinct().count(),
        "precautions": PrecautionDone.objects.filter(user=user).count(),
        "days_with_space": (today - timezone.localtime(first).date()).days + 1 if first else 0,
    }


def points_for(stats: dict) -> int:
    return (
        POINTS_PER_SPACE * stats["spaces"]
        + POINTS_PER_PLACEMENT * stats["placements"]
        + POINTS_PER_SPECIES * stats["species"]
        + POINTS_PER_PRECAUTION * stats["precautions"]
        + POINTS_PER_DAY * stats["days_with_space"]
    )


@dataclass(frozen=True)
class LevelInfo:
    index: int  # 0-based position in LEVELS
    name: str
    points: int
    next_name: str | None
    points_to_next: int
    pct: float  # progress inside the current level, 0..1


def level_for_points(points: int) -> LevelInfo:
    idx = max(i for i, (threshold, _name) in enumerate(LEVELS) if points >= threshold)
    nxt = LEVELS[idx + 1] if idx + 1 < len(LEVELS) else None
    pct = (points - LEVELS[idx][0]) / (nxt[0] - LEVELS[idx][0]) if nxt else 1.0
    return LevelInfo(
        index=idx,
        name=LEVELS[idx][1],
        points=points,
        next_name=nxt[1] if nxt else None,
        points_to_next=nxt[0] - points if nxt else 0,
        pct=min(1.0, pct),
    )


def level_info(user, *, today=None) -> LevelInfo:
    return level_for_points(points_for(activity_stats(user, today=today)))


@dataclass(frozen=True)
class CollectionItem:
    plant: Plant
    placed: bool
    count: int = 0  # real number of plants of this species
    first_planted: date | None = None


def collection(user) -> list[CollectionItem]:
    """Every catalog species: placed ones first (rarest first), then the
    undiscovered ones as silhouettes — like the prototype's collection."""
    by_plant = defaultdict(list)
    for pl in Placement.objects.filter(space__user=user).select_related("plant"):
        by_plant[pl.plant_id].append(pl)

    items = []
    for plant in Plant.objects.all():
        pls = by_plant.get(plant.pk, [])
        if not pls:
            items.append(CollectionItem(plant=plant, placed=False))
            continue
        count = sum(p.count if p.count is not None else (p.plant.default_count or 1) for p in pls)
        first = min(p.planted_at or p.created_at.date() for p in pls)
        items.append(CollectionItem(plant=plant, placed=True, count=count, first_planted=first))

    items.sort(key=lambda i: (not i.placed, -i.plant.rarity, i.plant.name))
    return items
