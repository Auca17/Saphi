"""Profile math (M5): level, plant collection and achievement chains.

Everything here is computed from real user data — no fake progress.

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

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Count, Min, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import EmailLoginCode, RateLimitCounter
from apps.accounts.rate_limit import _digest, normalize_email
from apps.catalog.models import Plant
from apps.catalog.rules_adapter import all_pair_specs
from apps.share.models import ShareLink
from apps.spaces import engine
from apps.spaces.models import HarvestEntry, Placement
from apps.waitlist.models import Signup
from apps.weather.models import PrecautionDone
from saphi_art.descriptors import SPECIES

from .models import AchievementUnlock

logger = logging.getLogger(__name__)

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

# Tier labels shown to the user (Bronce / Plata / Oro).
TIER_NAMES = ("", "Bronce", "Plata", "Oro")


def activity_stats(user, *, today=None) -> dict:
    """The five signals that feed the level formula."""
    today = today or timezone.localdate()
    # Two aggregates instead of four separate COUNT/MIN queries.
    s = user.spaces.aggregate(n=Count("id"), first=Min("created_at"))
    pl = Placement.objects.filter(space__user=user).aggregate(
        n=Count("id"), species=Count("plant", distinct=True)
    )
    return {
        "spaces": s["n"],
        "placements": pl["n"],
        "species": pl["species"],
        "precautions": PrecautionDone.objects.filter(user=user).count(),
        "days_with_space": (
            (today - timezone.localtime(s["first"]).date()).days + 1 if s["first"] else 0
        ),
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

    @property
    def art_key(self) -> str | None:
        """saphi_art species key when the catalog species has art."""
        key = self.plant.art_key
        return key if key in SPECIES else None

    @property
    def rarity_pill(self) -> tuple[str, str]:
        """(css variant, label) — same rarity ladder as the prototype's rar()."""
        rarity = self.plant.rarity
        if rarity >= 8:
            return "crit", "Rara"
        if rarity >= 3:
            return "warn", "Poco común"
        return "plain", "Común"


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


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def activity_streak_weeks(user, *, today=None) -> int:
    """Consecutive weeks (Mon–Sun) with at least one recorded activity:
    a space or placement created, or a precaution marked done. The streak
    stays alive during the current week until it ends."""
    today = today or timezone.localdate()
    days = set()
    for qs in (
        user.spaces.values_list("created_at", flat=True),
        Placement.objects.filter(space__user=user).values_list("created_at", flat=True),
        PrecautionDone.objects.filter(user=user).values_list("done_at", flat=True),
    ):
        days.update(timezone.localtime(dt).date() for dt in qs)
    mondays = {_monday(d) for d in days}
    cursor = _monday(today)
    if cursor not in mondays:
        cursor -= timedelta(days=7)
    streak = 0
    while cursor in mondays:
        streak += 1
        cursor -= timedelta(days=7)
    return streak


@dataclass(frozen=True)
class Chain:
    key: str
    name: str
    icon: str
    unit_one: str  # thing being counted, singular: "especie plantada"
    unit_many: str  # plural: "especies plantadas"
    tiers: tuple[int, int, int]
    value: int
    tier: int  # 0..3 tiers already reached
    next: int | None  # next threshold, None when the chain is complete
    pct: float  # progress inside the current tier, 0..1

    @property
    def tier_name(self) -> str:
        return TIER_NAMES[self.tier]

    @property
    def remaining(self) -> int:
        return self.next - self.value if self.next else 0


def _chain(
    key: str, name: str, icon: str, unit_one: str, unit_many: str, tiers: tuple, value: int
) -> Chain:
    tier = sum(1 for t in tiers if value >= t)
    nxt = tiers[tier] if tier < len(tiers) else None
    prev = tiers[tier - 1] if tier else 0
    pct = min(1.0, (value - prev) / (nxt - prev)) if nxt else 1.0
    return Chain(
        key=key,
        name=name,
        icon=icon,
        unit_one=unit_one,
        unit_many=unit_many,
        tiers=tiers,
        value=value,
        tier=tier,
        next=nxt,
        pct=pct,
    )


def _clean_spaces(user) -> int:
    """Spaces with 3+ plants and no open issue (prototype 'perfect')."""
    # placements__plant prefetch: the engine reads pl.plant for every row —
    # without the join it lazy-loads one query per placement (N+1). Raw
    # issue objects skip the GlossLinker query the JSON payloads need.
    pairs = all_pair_specs()
    count = 0
    for space in user.spaces.prefetch_related("placements__plant"):
        placements = space.placements.all()
        if len(placements) < 3:
            continue
        if all(
            i.severity == "good"
            for i in engine.issue_objects(space, placements=placements, pairs=pairs)
        ):
            count += 1
    return count


def _pollinator_max(user) -> int:
    """Most distinct pollinator species inside a single space."""
    best = 0
    for space in user.spaces.prefetch_related("placements__plant"):
        species = {p.plant_id for p in space.placements.all() if p.plant.pollinator}
        best = max(best, len(species))
    return best


def achievement_chains(user, *, today=None) -> list[Chain]:
    """The earnable prototype chains, ordered closest-to-next-tier first.

    Only chains whose counter has a real code path are listed:
    'Lector de sol' (sun-study photo analysis, out of scope per
    docs/BUILD.md §9) is still parked — see docs/profile.md
    'Future chains'. 'Cosechador' returned with the harvest log.
    """
    chains = [
        _chain(
            "coleccionista",
            "Coleccionista",
            "leaf",
            _("especie plantada"),
            _("especies plantadas"),
            (5, 15, 30),
            Placement.objects.filter(space__user=user).values("plant").distinct().count(),
        ),
        _chain(
            "constancia",
            "Constancia",
            "flame",
            _("semana seguida"),
            _("semanas seguidas"),
            (4, 12, 26),
            activity_streak_weeks(user, today=today),
        ),
        _chain(
            "buenos-vecinos",
            "Buenos vecinos",
            "shield",
            _("espacio sin problemas"),
            _("espacios sin problemas"),
            (1, 3, 5),
            _clean_spaces(user),
        ),
        _chain(
            "polinizadores",
            "Amigo de los polinizadores",
            "flower",
            _("especie polinizadora en un espacio"),
            _("especies polinizadoras en un espacio"),
            (3, 5, 8),
            _pollinator_max(user),
        ),
        _chain(
            "cosechador",
            "Cosechador",
            "basket",
            _("cosecha anotada"),
            _("cosechas anotadas"),
            (1, 10, 50),
            HarvestEntry.objects.filter(placement__space__user=user).count(),
        ),
        _chain(
            "previsor-clima",
            "Previsor del clima",
            "cloud",
            _("precaución de clima tomada"),
            _("precauciones de clima tomadas"),
            (1, 10, 25),
            PrecautionDone.objects.filter(user=user).count(),
        ),
    ]
    # Prototype order: unfinished chains first, closest to the next tier.
    return sorted(chains, key=lambda c: (c.next is None, -c.pct))


def record_unlocks(user, chains=None) -> list[tuple[Chain, int]]:
    """Persist newly reached tiers and return them for the one-time
    celebration. Rows are only a 'was already celebrated' ledger — the
    displayed tier is always recomputed live."""
    chains = chains or achievement_chains(user)
    seen = set(AchievementUnlock.objects.filter(user=user).values_list("chain", "tier"))
    new, to_create = [], []
    for chain in chains:
        for tier in range(1, chain.tier + 1):
            if (chain.key, tier) not in seen:
                to_create.append(AchievementUnlock(user=user, chain=chain.key, tier=tier))
                new.append((chain, tier))
    if to_create:
        AchievementUnlock.objects.bulk_create(to_create)
    return new


def export_data(user) -> dict:
    """Small GDPR-style JSON export: profile, spaces and placements —
    only the rows that belong to the user."""
    spaces = []
    share_links = []
    for space in user.spaces.prefetch_related(
        "placements__plant", "placements__harvests", "zones"
    ).select_related("share_link"):
        link = getattr(space, "share_link", None)
        if link:
            share_links.append(
                {
                    "space": space.name,
                    "url_path": link.get_absolute_url(),
                    "show_name": link.show_name,
                    "created_at": link.created_at.isoformat(),
                }
            )
        spaces.append(
            {
                "name": space.name,
                "kind": space.kind,
                "width_cm": space.width_cm,
                "length_cm": space.length_cm,
                "depth_cm": space.depth_cm,
                "irrigation": space.irrigation,
                "zones": [
                    {
                        "kind": z.get_kind_display(),
                        "x_cm": z.x_cm,
                        "y_cm": z.y_cm,
                        "width_cm": z.width_cm,
                        "length_cm": z.length_cm,
                    }
                    for z in space.zones.all()
                ],
                "created_at": space.created_at.isoformat(),
                "placements": [
                    {
                        "plant": p.plant.name,
                        "scientific_name": p.plant.scientific_name,
                        "x_cm": p.x_cm,
                        "y_cm": p.y_cm,
                        "pot_diameter_cm": p.pot_diameter_cm,
                        "count": p.count,
                        "planted_at": p.planted_at.isoformat() if p.planted_at else None,
                        "notes": p.notes,
                        "harvests": [
                            {
                                "date": e.date.isoformat(),
                                "amount": float(e.amount) if e.amount is not None else None,
                                "unit": e.unit,
                                "note": e.note,
                            }
                            for e in p.harvests.all()
                        ],
                    }
                    for p in space.placements.all()
                ],
            }
        )
    level = level_info(user)
    return {
        "exported_at": timezone.now().isoformat(),
        "profile": {
            "email": user.email,
            "zone": user.zone,
            "joined": user.date_joined.isoformat(),
            "level": {"name": level.name, "points": level.points},
        },
        "spaces": spaces,
        "share_links": share_links,
        "saved_plants": [
            {"plant": s.plant.name, "saved_at": s.created_at.isoformat()}
            for s in user.saved_plants.select_related("plant").order_by("created_at")
        ],
        "precautions_done": [
            {"key": p.key, "done_at": p.done_at.isoformat()}
            for p in user.precautions_done.order_by("done_at")
        ],
        "achievement_unlocks": [
            {"chain": u.chain, "tier": u.tier, "earned_at": u.earned_at.isoformat()}
            for u in user.achievement_unlocks.order_by("earned_at")
        ],
    }


def delete_account(user) -> None:
    """Erase the user and everything tied to them, as the privacy page
    promises. user.delete() cascades spaces → placements → harvests,
    issue sightings, care task states, precaution dones and unlocks;
    codes and email rate-limit counters are keyed by
    the email (digest), waitlist signups keyed by the same email go too,
    and every session is killed so no device stays signed in.

    Writes one audit line after the commit: user id and row counts only,
    never PII."""
    uid, email = user.pk, user.email
    digest = _digest(normalize_email(email))
    counts = {
        "spaces": user.spaces.count(),
        "placements": Placement.objects.filter(space__user=user).count(),
        "share_links": ShareLink.objects.filter(space__user=user).count(),
        "harvests": HarvestEntry.objects.filter(placement__space__user=user).count(),
        "precautions": PrecautionDone.objects.filter(user=user).count(),
        "unlocks": AchievementUnlock.objects.filter(user=user).count(),
        "signups": Signup.objects.filter(email__iexact=email).count(),
    }
    sessions = 0
    with transaction.atomic():
        EmailLoginCode.objects.filter(email=email).delete()
        RateLimitCounter.objects.filter(
            Q(key__startswith=f"accounts:code:email:{digest}:")
            | Q(key__startswith=f"accounts:verify:email:{digest}:")
        ).delete()
        Signup.objects.filter(email__iexact=email).delete()
        for session in Session.objects.all():
            try:
                owner = session.get_decoded().get("_auth_user_id")
            except Exception:  # noqa: S112 — skip corrupt or other-backend session data
                continue
            if str(owner) == str(uid):
                session.delete()
                sessions += 1
        user.delete()
    logger.info(
        "account deleted user_id=%s spaces=%s placements=%s share_links=%s harvests=%s "
        "precautions=%s unlocks=%s signups=%s sessions=%s",
        uid,
        counts["spaces"],
        counts["placements"],
        counts["share_links"],
        counts["harvests"],
        counts["precautions"],
        counts["unlocks"],
        counts["signups"],
        sessions,
    )
