"""Guided onboarding logic: waitlist prefill, space presets, plant
suggestions and the first-space creation (O1/O2).

Everything here is pure server-side helpers so the views stay thin and
the rules can be tested without the HTTP layer.
"""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.catalog.models import Plant
from apps.spaces.engine import find_free_spot
from apps.spaces.models import Placement, Space
from apps.waitlist.models import Signup

# The four real space types offered in step 2 (Signup's "sin_espacio"
# has no onboarding meaning — skipping is the answer there).
SPACE_TYPES = ("patio", "balcon", "terraza", "huerta")

SPACE_TYPE_LABELS = {
    "patio": _("patio"),
    "balcon": _("balcón"),
    "terraza": _("terraza"),
    "huerta": _("huerta"),
}

# (label, width_cm, length_cm) — friendly approximations, not surveys.
SPACE_PRESETS = {
    "balcon": [
        (_("Balcón chico 1 × 3 m"), 100, 300),
        (_("Balcón 2 × 4 m"), 200, 400),
    ],
    "patio": [
        (_("Patio chico 3 × 4 m"), 300, 400),
        (_("Patio 4 × 6 m"), 400, 600),
    ],
    "terraza": [
        (_("Terraza chica 2 × 3 m"), 200, 300),
        (_("Terraza 4 × 4 m"), 400, 400),
    ],
    "huerta": [
        (_("Huerta chica 1 × 2 m"), 100, 200),
        (_("Huerta 2 × 4 m"), 200, 400),
    ],
}

DEFAULT_PRESET = ("patio", 300, 400)


def waitlist_signup(user):
    """O2: the waitlist Signup matching this email (iexact), or None.

    Read-only — onboarding never mutates waitlist data.
    """
    return Signup.objects.filter(email__iexact=user.email).select_related("nursery").first()


def _fits(plant, width_cm, length_cm):
    """Adult footprint fits the space, in either orientation."""
    sx, sy = plant.spread_x_cm_max, plant.spread_y_cm_max
    return (sx <= width_cm and sy <= length_cm) or (sy <= width_cm and sx <= length_cm)


def _is_easy(plant):
    """Fit for a first garden: outdoors all year, comes back every spring,
    stays put and carries no toxicity warning."""
    return not (
        plant.toxic_people
        or plant.toxic_pets
        or plant.local_fit
        or plant.invasive
        or "frostTender" in (plant.traits or [])
        or plant.lifecycle == Plant.Lifecycle.ANNUAL
    )


def suggest_plants(kind, width_cm, length_cm, month, limit=4):
    """Species that fit the space: sowable now first, then the easy ones.

    `kind` is the Space kind (garden|harvest). `month` is 1-12, southern
    hemisphere — matching the catalog's sowing_months. Species flagged
    invasive in Argentina are never pushed to a beginner.
    """
    candidates = [
        p
        for p in Plant.objects.filter(kind=kind).exclude(invasive_ar=True)
        if _fits(p, width_cm, length_cm)
    ]
    candidates.sort(
        key=lambda p: (
            month not in (p.sowing_months or []),
            kind == "garden" and not _is_easy(p),
            p.spread_x_cm_max * p.spread_y_cm_max,
            p.name,
        )
    )
    return candidates[:limit]


def suggest_compatible_plants(kind, width_cm, length_cm, month, picks=4, pool=15):
    """Up to `picks` suggestions that auto-place without a rule warning.

    Simulates the exact placement `create_first_space` performs — same
    `find_free_spot` scan, same footprint rotation, same space defaults —
    and keeps a candidate only if adding it to the simulated space leaves
    `compute_issues` clean. The pre-checked trio therefore never greets
    the new user with a crowding, shade or soil warning.
    """
    import saphi_rules as rules
    from apps.catalog.rules_adapter import all_pair_specs, plant_spec
    from apps.spaces.models import MENDOZA_SOIL_PH

    pairs = all_pair_specs()
    placements: list = []
    chosen = []

    def rules_space():
        return rules.Space(
            width_cm=width_cm,
            length_cm=length_cm,
            placements=tuple(placements),
            cell_size_cm=10,
            orientation_deg=0,
            season=rules.SEASON_TODAY,
            soil_ph=MENDOZA_SOIL_PH,
            kind=kind,
            today=timezone.localdate(),
        )

    for plant in suggest_plants(kind, width_cm, length_cm, month, limit=pool):
        spec = plant_spec(plant)
        sx, sy = spec.spread_x_cm, spec.spread_y_cm
        if not (sx <= width_cm and sy <= length_cm):
            sx, sy = sy, sx  # rotated footprint, same as create_first_space
        spot = rules.find_free_spot(rules_space(), sx, sy)
        if not spot.ok:
            continue
        placements.append(
            rules.Placement(
                id=plant.slug,
                plant=spec,
                x_cm=spot.x_cm,
                y_cm=spot.y_cm,
                spread_x_cm=sx,
                spread_y_cm=sy,
            )
        )
        issues = rules.compute_issues(rules_space(), pairs)
        if any(i.severity != rules.SEVERITY_GOOD for i in issues):
            placements.pop()
            continue
        chosen.append(plant)
        if len(chosen) >= picks:
            break
    return chosen


def create_first_space(user, space_type, width_cm, length_cm, plant_slugs):
    """Create the guided first space and drop each chosen plant on the
    first free spot (the same findFreeSpot the sandbox API uses).

    Plants that are unknown, flagged invasive in Argentina, or simply do
    not fit are skipped rather than overlapping. Rotated footprints are
    stored as size overrides so the ellipse lands the way it was checked.
    Returns the Space.
    """
    from .models import FunnelEvent

    kind = Space.Kind.HARVEST if space_type == "huerta" else Space.Kind.GARDEN
    space = Space.objects.create(
        user=user,
        kind=kind,
        name=_("Mi %(tipo)s") % {"tipo": str(SPACE_TYPE_LABELS[space_type])},
        width_cm=width_cm,
        length_cm=length_cm,
    )
    seen = set()
    for slug in plant_slugs:
        if slug in seen:
            continue
        seen.add(slug)
        plant = Plant.objects.filter(slug=slug, kind=kind).exclude(invasive_ar=True).first()
        if plant is None or not _fits(plant, width_cm, length_cm):
            continue
        sx, sy = plant.spread_x_cm_max, plant.spread_y_cm_max
        overrides = {}
        if not (sx <= width_cm and sy <= length_cm):
            sx, sy = sy, sx
            overrides = {"spread_x_cm": sx, "spread_y_cm": sy}
        spot = find_free_spot(space, sx, sy)
        if not spot.ok:
            continue
        Placement.objects.create(
            space=space, plant=plant, x_cm=spot.x_cm, y_cm=spot.y_cm, **overrides
        )
    FunnelEvent.record(user, FunnelEvent.Step.FIRST_SPACE_CREATED)
    return space
