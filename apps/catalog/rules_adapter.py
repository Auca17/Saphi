"""Catalog -> saphi_rules conversion (the Django side of the boundary).

`saphi_rules` is pure Python and must not import Django, so this module does
the mapping the other way around: ORM rows become PlantSpec/PairSpec values.

Size policy: the catalog stores adult sizes as min/max ranges; the rules work
on a single footprint per plant. We take the *max* of each range — the adult
worst case, consistent with how the prototype treats catalog sizes.
"""

from apps.catalog.models import PairRelation, Plant
from saphi_rules import PairSpec, PlantSpec


def plant_spec(plant: Plant) -> PlantSpec:
    """Map a catalog Plant to the engine's PlantSpec (id = slug)."""
    days = (
        (plant.days_to_harvest_min, plant.days_to_harvest_max)
        if plant.days_to_harvest_min is not None and plant.days_to_harvest_max is not None
        else None
    )
    return PlantSpec(
        id=plant.slug,
        name=plant.name,
        gender=plant.g,
        scientific_name=plant.scientific_name,
        family=plant.family,
        kind=plant.kind,
        height_cm=plant.height_cm_max,
        spread_x_cm=plant.spread_x_cm_max,
        spread_y_cm=plant.spread_y_cm_max,
        spacing_cm=plant.spacing_cm,
        sun=plant.sun,
        water=plant.water,
        ph_min=float(plant.ph_min),
        ph_max=float(plant.ph_max),
        lifecycle=plant.lifecycle,
        sowing_months_south=tuple(plant.sowing_months),
        days_to_harvest=days,
        default_count=plant.default_count,
        rarity=plant.rarity,
        color=plant.color,
        emoji=plant.emoji,
        traits=tuple(plant.traits),
        invasive=plant.invasive,
        invasive_ar=plant.invasive_ar,
        allelopathic=plant.allelopathic,
        pollinator=plant.pollinator,
        native=plant.native,
        sun_hours_min=plant.sun_hours_min,
        sun_hours_ideal=plant.sun_hours_ideal,
        allelopathy_radius_cm=plant.allelopathy_radius_cm,
        allelopathy_sensitive=plant.allelopathy_sensitive,
        toxic_people=plant.toxic_people,
    )


def pair_spec(rel: PairRelation) -> PairSpec:
    """Map a catalog PairRelation to the engine's PairSpec (ids are slugs)."""
    return PairSpec(
        a_id=rel.plant_a.slug,
        b_id=rel.plant_b.slug,
        kind=rel.kind,
        reason=rel.reason,
        confidence=rel.confidence,
    )


def all_pair_specs() -> list[PairSpec]:
    """Every pair relation in the catalog, for `compute_issues(space, ...)`."""
    return [pair_spec(rel) for rel in PairRelation.objects.select_related("plant_a", "plant_b")]
