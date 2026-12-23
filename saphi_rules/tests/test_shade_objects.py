"""Hand-drawn shade (demo-v4 S7, S7b): effective sun hours per plant and
the "Poco sol" / "Sombra que ayuda" findings.

Model: solid things (wall, roof or eave, the neighbour's tree) have a
footprint and a height; their shadow is computed hour by hour from the sun
for the space's latitude, season and orientation, so it moves through the
day. A shade cloth is the ground under it, its hours and the % it blocks:
effective hours = unshaded direct hours + hours under cloth x pass-through.
"""

from dataclasses import replace
from datetime import date

import pytest

from saphi_rules import (
    Obstacle,
    compute_issues,
    daylight_window,
    sun_hours_at,
    sun_needs,
    sun_times,
)
from saphi_rules.sun import hour_ranges

from .factories import placement, space, spec

SUMMER_DAY = date(2026, 12, 10)  # southern summer: sun up ~6:30 to ~20:40
WINTER_DAY = date(2026, 6, 20)  # southern winter: sun up ~8:40 to ~18:30


def wall(height=250, **kw):
    """A 2.5 m wall running east-west at y = 200..220, longer than the bed."""
    base = {"id": "w1", "kind": "wall", "x_cm": -200, "y_cm": 200, "width_cm": 800, "length_cm": 20}
    base.update(kw)
    return Obstacle(height_cm=height, **base)


def cloth(pct=50, from_hour=0, to_hour=24, **kw):
    base = {"id": "c1", "kind": "cloth", "x_cm": 0, "y_cm": 0, "width_cm": 200, "length_cm": 200}
    base.update(kw)
    return Obstacle(from_hour=from_hour, to_hour=to_hour, blocks_pct=pct, **base)


def shaded_space(placements, obstacles, today=SUMMER_DAY, season="today", **kw):
    return replace(
        space(placements=placements, today=today, season=season, **kw),
        obstacles=tuple(obstacles),
    )


class TestDaylight:
    def test_mendoza_summer_and_winter(self):
        assert daylight_window(space(today=SUMMER_DAY)) == (7, 21)
        assert daylight_window(space(today=WINTER_DAY)) == (9, 19)

    def test_sunrise_and_sunset_on_the_local_clock(self):
        rise, sets = sun_times(space(today=SUMMER_DAY))
        assert 6.3 < rise < 6.7 and 20.5 < sets < 20.8  # solar noon ~13:35
        rise, sets = sun_times(space(today=WINTER_DAY))
        assert 8.5 < rise < 8.8 and 18.3 < sets < 18.7

    def test_season_selector_wins_over_today(self):
        assert daylight_window(space(today=SUMMER_DAY, season="winter")) == (9, 19)

    def test_hour_ranges_copy(self):
        assert hour_ranges([7, 8, 9, 15, 16]) == "de 7 a 10 h y de 15 a 17 h"
        assert hour_ranges([9]) == "de 9 a 10 h"


class TestSunNeeds:
    @pytest.mark.parametrize(
        ("sun", "needs"), [("full", (6, 8)), ("partial", (3, 5)), ("shade", (1, 3))]
    )
    def test_falls_back_to_the_sun_enum(self, sun, needs):
        assert sun_needs(spec("x", sun=sun)) == needs

    def test_reads_optional_catalog_hours(self):
        class WithHours:
            sun = "full"
            sun_hours_min = 7
            sun_hours_ideal = 10

        assert sun_needs(WithHours()) == (7, 10)

    def test_ideal_never_below_min(self):
        class Odd:
            sun = "partial"
            sun_hours_min = 6
            sun_hours_ideal = None

        assert sun_needs(Odd()) == (6, 6)


class TestShadowMovesWithTheSun:
    def test_open_ground_gets_the_whole_day(self):
        h = sun_hours_at(shaded_space([], []), 100, 100)
        assert (h.start, h.end) == (7, 21)
        assert h.direct == 14 and h.effective == 14 and h.covered_by == ()

    def test_a_north_wall_shades_all_winter_long_in_mendoza(self):
        # south of the equator the sun goes through the north: in winter the
        # 2.5 m wall's shadow lies across the bed to its south all day
        s = shaded_space([], [wall()], today=WINTER_DAY)
        south = sun_hours_at(s, 200, 330)
        assert south.effective == 0 and set(south.blocker) == {"w1"}
        assert sun_hours_at(s, 200, 100).effective == 10  # north of it: full sun

    def test_the_same_wall_barely_shades_in_summer(self):
        # summer noon sun is almost overhead (~80 deg): the shadow is short
        s = shaded_space([], [wall()])
        assert sun_hours_at(s, 200, 330).effective == 14
        north = sun_hours_at(s, 200, 100)
        # only early morning and late evening, when the sun is to the south
        assert north.effective == 11
        assert [b for b in north.blocker if b] == ["w1"] * 3
        assert north.blocker[0] == "w1" and north.blocker[-1] == "w1"

    def test_northern_latitude_flips_the_shadow(self):
        # December north of the equator: the sun goes through the south, so
        # the shadow falls to the north of the wall instead
        s = shaded_space([], [wall()], today=date(2026, 12, 21), latitude=40.4)
        assert sun_hours_at(s, 200, 100).effective == 0
        assert sun_hours_at(s, 200, 330).effective == sun_hours_at(s, 200, 330).end - (
            sun_hours_at(s, 200, 330).start
        )

    def test_orientation_turns_the_plan(self):
        # top edge facing south (180 deg): the winter shadow now falls "up"
        s = shaded_space([], [wall()], today=WINTER_DAY, orientation_deg=180)
        assert sun_hours_at(s, 200, 100).effective == 0
        assert sun_hours_at(s, 200, 330).effective == 10

    def test_a_tree_to_the_east_shades_only_the_morning(self):
        tree = Obstacle(
            id="t1", kind="tree", x_cm=400, y_cm=150, width_cm=200, length_cm=200, height_cm=600
        )
        h = sun_hours_at(shaded_space([], [tree]), 100, 250)
        shaded = [h.start + k for k, b in enumerate(h.blocker) if b]
        assert shaded == [8, 9, 10, 11]  # progressive: it arrives, then moves away

    def test_a_roof_shades_under_it_only_when_the_sun_is_high(self):
        roof = Obstacle(
            id="r1", kind="roof", x_cm=200, y_cm=200, width_cm=200, length_cm=200, height_cm=250
        )
        summer = sun_hours_at(shaded_space([], [roof]), 300, 300)
        assert [summer.start + k for k, b in enumerate(summer.blocker) if b] == [12, 13, 14]
        # low winter sun slips under the eave
        assert sun_hours_at(shaded_space([], [roof], today=WINTER_DAY), 300, 300).effective == 10

    def test_a_heightless_wall_with_hours_is_a_static_patch(self):
        # S7-style obstacle (no height, its own hours): still read as before
        old = Obstacle(
            id="w0", kind="wall", x_cm=0, y_cm=0, width_cm=200, length_cm=200,
            from_hour=0, to_hour=19,
        )  # fmt: skip
        h = sun_hours_at(shaded_space([], [old]), 100, 100)
        assert h.effective == 2 and h.covered_by == ("w0",)

    def test_no_height_no_shadow(self):
        h = sun_hours_at(shaded_space([], [wall(height=0)], today=WINTER_DAY), 300, 330)
        assert h.effective == 10


class TestCloth:
    def test_founders_example_3_direct_plus_4_under_half_cloth_is_5(self):
        # a 50 % cloth over 13-17 (4 h); an opaque cover (100 %, engine
        # level) over the rest of the day except 17-20 -> 3 + 4 x 0.5 = 5
        s = shaded_space(
            [],
            [
                cloth(50, 13, 17),
                cloth(100, 0, 13, id="c2"),
                cloth(100, 20, 24, id="c3"),
            ],
        )
        h = sun_hours_at(s, 100, 100)
        assert h.direct == 3
        assert h.under_cloth == 4
        assert h.effective == 5

    def test_a_point_outside_the_cloth_is_not_shaded(self):
        s = shaded_space([], [cloth(50)])
        assert sun_hours_at(s, 250, 50).effective == 14
        assert sun_hours_at(s, 200, 200).effective == 7  # edges count as inside

    def test_two_cloths_stack(self):
        s = shaded_space([], [cloth(50), cloth(50, id="c2")])
        assert sun_hours_at(s, 50, 50).effective == pytest.approx(14 * 0.25)


class TestLowSun:
    def test_tomato_behind_a_north_wall_in_winter(self):
        tom = placement("tomato", 200, 330)
        (i,) = compute_issues(shaded_space([tom], [wall()], today=WINTER_DAY))
        assert i.kind == "low_sun"
        assert i.severity == "crit"
        assert i.type_label == "Poco sol"
        assert i.confidence == "Estimado"
        assert i.placement_ids == ("tomato", "tomato")
        assert i.message == (
            "El tomate necesita 6 h de sol y acá le llegan unas 0. La pared le hace "
            "sombra de 9 a 19 h. Movelo fuera de la sombra de la pared, a un lugar con "
            "más sol."
        )
        assert i.params["effective_h"] == "0"
        assert i.params["min_h"] == "6"

    def test_warn_when_short_but_not_by_half(self):
        tree = Obstacle(
            id="t1", kind="tree", x_cm=400, y_cm=150, width_cm=200, length_cm=200, height_cm=600
        )
        # lettuce-like need of 12 h: gets 10 -> warn, names the morning
        tall_need = spec("greedy", sun="full", sun_hours_min=12)
        p = placement("greedy", 100, 250, plant=tall_need)
        (i,) = compute_issues(shaded_space([p], [tree]))
        assert i.severity == "warn"
        assert "El árbol del vecino le hace sombra de 8 a 12 h." in i.message
        assert "Movela fuera de la sombra del árbol del vecino" in i.message

    def test_enough_sun_is_quiet(self):
        mint = placement("mint", 200, 100)  # partial, needs 3 h; gets 11 in summer
        assert compute_issues(shaded_space([mint], [wall()])) == []

    def test_cloth_out_of_summer_suggests_removing_it(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [cloth(80)], today=WINTER_DAY))
        # 10 h of winter daylight x 20 % = 2 h
        assert i.kind == "low_sun"
        assert i.message == (
            "El tomate necesita 6 h de sol y acá le llegan unas 2. Fuera del verano "
            "la media sombra le quita demasiada luz: sacala hasta que vuelva el calor "
            "o movelo a un lugar con más sol."
        )

    def test_half_hours_use_a_comma(self):
        tom = placement("tomato", 100, 100)
        # 80 % cloth all day in winter, 65 % ... : 10 h x 0.35 = 3.5 -> "3,5"
        (i,) = compute_issues(shaded_space([tom], [cloth(65)], today=WINTER_DAY))
        assert "le llegan unas 3,5." in i.message

    def test_roof_phrase(self):
        roof = Obstacle(
            id="r1", kind="roof", x_cm=0, y_cm=0, width_cm=400, length_cm=400, height_cm=60
        )
        # a low, wide roof: the ground under it never sees the sun
        tom = placement("tomato", 200, 200)
        (i,) = compute_issues(shaded_space([tom], [roof]))
        assert i.message.endswith("Sacalo de abajo del techo, a un lugar con más sol.")

    def test_too_heavy_cloth_in_summer_suggests_a_lighter_one(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [cloth(80)]))
        assert i.message.endswith(
            "Probá con una malla más liviana (35 %) o movelo a un lugar con más sol."
        )


class TestShadeHelps:
    def test_cloth_over_lettuce_in_summer_is_a_plus(self):
        mint = placement("mint", 100, 100)  # partial
        (i,) = compute_issues(shaded_space([mint], [cloth(50)]))
        assert i.kind == "shade_helps"
        assert i.severity == "good"
        assert i.type_label == "Sombra que ayuda"
        assert i.message == (
            "La menta está bajo la media sombra: en verano la protege del sol más fuerte "
            "y le siguen llegando unas 7 h de sol, le alcanza."
        )

    def test_light_cloth_over_tomato_in_summer_is_a_plus(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [cloth(35, 13, 18)]))
        assert i.kind == "shade_helps"
        assert i.message.startswith("El tomate está bajo la media sombra: en verano lo protege")

    def test_heavy_cloth_over_tomato_is_not_praised(self):
        tom = placement("tomato", 100, 100)
        # 80 % for 3 h at siesta: 11 h direct + 0.6 -> enough, but too heavy
        assert compute_issues(shaded_space([tom], [cloth(80, 13, 16)])) == []

    def test_no_praise_out_of_summer(self):
        mint = placement("mint", 100, 100)
        assert compute_issues(shaded_space([mint], [cloth(35)], today=WINTER_DAY)) == []


class TestNoObstaclesNoChange:
    def test_space_without_obstacles_has_an_empty_tuple(self):
        assert space().obstacles == ()

    def test_obstacle_issues_go_after_pair_issues(self):
        a = placement("tomato", 200, 330)
        b = placement("mint", 220, 330)  # overlaps the tomato: crowding first
        issues = compute_issues(shaded_space([a, b], [wall()], today=WINTER_DAY))
        assert [i.kind for i in issues] == ["crowding", "invasive", "low_sun", "low_sun"]
