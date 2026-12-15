"""demo-v4 (S1, S2, S4, S8): migration 0007 seeds the common Mendoza trees
and part-sun crops, and the seeded walnut warns a tomato through the real
catalog -> rules path."""

import pytest

from apps.catalog.models import Plant
from apps.catalog.rules_adapter import all_pair_specs, plant_spec
from apps.catalog.seed_data_v4 import PLANTS_V4
from saphi_rules import Placement, Space, compute_issues

pytestmark = pytest.mark.django_db

V4_TREES = {
    "Juglans regia",
    "Morus alba",
    "Fraxinus excelsior",
    "Platanus × hispanica",
    "Olea europaea",
    "Jacaranda mimosifolia",
    "Melia azedarach",
    "Ficus carica",
    "Punica granatum",
    "Prunus armeniaca",
    "Prunus persica",
    "Prunus domestica",
    "Cydonia oblonga",
}
V4_OTHERS = {
    "Solanum tuberosum",
    "Spinacia oleracea",
    "Eruca vesicaria",
    "Raphanus sativus",
    "Beta vulgaris",
    "Pisum sativum",
    "Allium sativum",
    "Cucumis sativus",
    "Vaccinium corymbosum",
    "Vitis vinifera",
}


def plant(slug):
    return Plant.objects.get(slug=slug)


def test_seeds_the_mendoza_trees_and_new_crops():
    names = set(Plant.objects.values_list("scientific_name", flat=True))
    assert V4_TREES | V4_OTHERS <= names
    assert {p["scientific_name"] for p in PLANTS_V4} == V4_TREES | V4_OTHERS
    for sci in V4_TREES:
        p = Plant.objects.get(scientific_name=sci)
        assert p.lifecycle == "tree", sci
        assert p.height_cm_max >= 400 and p.spread_x_cm_max >= 300, sci
        assert p.root_depth_cm_max and p.root_spread_cm_max, sci


def test_new_species_carry_their_sources_and_v4_data():
    for entry in PLANTS_V4:
        p = Plant.objects.get(scientific_name=entry["scientific_name"])
        assert p.sources["catalog"], p.name
        assert "sun_hours" in p.sources, p.name
        assert p.sun_hours_min and p.sun_hours_ideal, p.name


def test_invasive_rooted_trees_say_how_far_from_walls():
    for slug in ("morera", "platano", "jacaranda", "higuera", "fresno"):
        p = plant(slug)
        assert p.keep_from_walls_cm, slug
        assert p.sources["walls"].startswith("Aproximado"), slug


def test_chinaberry_fruit_is_toxic_for_kids_and_pets():
    p = plant("paraiso")
    assert p.toxic_people and p.toxic_pets
    assert "frutos" in p.toxicity_note
    assert p.sources["toxicity"].startswith("Confianza alta")


def test_walnut_reach_is_documented_honestly():
    n = plant("nogal")
    assert n.allelopathic and n.allelopathy_radius_cm == 950
    assert "media" in n.sources["allelopathy"]


def test_blueberry_needs_an_acid_pot():
    a = plant("arandano")
    assert a.needs_acid_soil
    assert a.local_fit == Plant.LocalFit.CONDITIONS
    assert any("sustrato ácido" in t for t in a.local_tips)


def test_seeded_walnut_warns_the_seeded_tomato():
    walnut = plant_spec(plant("nogal"))
    tomato = plant_spec(plant("tomate"))
    carrot = plant_spec(plant("zanahoria"))
    space = Space(
        width_cm=2000,
        length_cm=2000,
        placements=(
            Placement(id="n", plant=walnut, x_cm=1000, y_cm=1000),
            Placement(id="t", plant=tomato, x_cm=1000, y_cm=1700),
            Placement(id="z", plant=carrot, x_cm=1700, y_cm=1000),
        ),
    )
    issues = [i for i in compute_issues(space, all_pair_specs()) if i.kind == "competition"]
    assert [i.placement_ids for i in issues] == [("n", "t")]
    assert issues[0].message == (
        "El nogal suelta por las raíces una sustancia que frena el crecimiento del "
        "tomate (no lo vuelve tóxico para comer). Plantalo a más de 9,5 m del tronco "
        "o en maceta, y no uses hojas de nogal como mantillo."
    )


def test_hand_drawn_shade_uses_the_catalog_sun_hours():
    """The shade rule (PR #41) reads PlantSpec.sun_hours_min: menta is
    'partial' (the enum fallback asks 3 h) but the catalog says it gets by
    with 2 h, so 2 h of sun behind a wall is fine with the real data."""
    from dataclasses import replace
    from datetime import date

    from saphi_rules import Obstacle
    from saphi_rules.sun import daylight_window

    mint = plant_spec(plant("menta"))
    assert mint.sun == "partial" and mint.sun_hours_min == 2

    def low_sun(spec):
        base = Space(width_cm=400, length_cm=400, today=date(2026, 12, 10))
        _start, end = daylight_window(base)
        wall = Obstacle(
            id="w", kind="wall", x_cm=0, y_cm=0, width_cm=400, length_cm=400,
            from_hour=0, to_hour=end - 2,
        )  # fmt: skip
        space = replace(
            base,
            obstacles=(wall,),
            placements=(Placement(id="m", plant=spec, x_cm=200, y_cm=200),),
        )
        return [i for i in compute_issues(space, []) if i.kind == "low_sun"]

    assert low_sun(mint) == []
    fallback = replace(mint, sun_hours_min=None, sun_hours_ideal=None)
    assert [i.kind for i in low_sun(fallback)] == ["low_sun"]
