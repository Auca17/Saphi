"""Hand-drawn shade (demo-v4 S7): static shade objects, effective sun hours
per plant, and the "Poco sol" / "Sombra que ayuda" findings.

Model: a shade object is the rectangle of ground it keeps in shade, plus
the hours it blocks the sun. A shade cloth lets part of the sun through:
effective hours = direct hours + hours under cloth x (1 - blocked %).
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
)

from .factories import placement, space, spec

SUMMER_DAY = date(2026, 12, 10)  # southern summer: daylight 7 h to 20 h
WINTER_DAY = date(2026, 6, 20)  # southern winter: daylight 8 h to 18 h


def wall(from_hour=7, to_hour=16, **kw):
    base = {"id": "w1", "kind": "wall", "x_cm": 0, "y_cm": 0, "width_cm": 200, "length_cm": 200}
    base.update(kw)
    return Obstacle(from_hour=from_hour, to_hour=to_hour, **base)


def cloth(pct=50, from_hour=7, to_hour=20, **kw):
    base = {"id": "c1", "kind": "cloth", "x_cm": 0, "y_cm": 0, "width_cm": 200, "length_cm": 200}
    base.update(kw)
    return Obstacle(from_hour=from_hour, to_hour=to_hour, blocks_pct=pct, **base)


def shaded_space(placements, obstacles, today=SUMMER_DAY, season="today"):
    return replace(
        space(placements=placements, today=today, season=season),
        obstacles=tuple(obstacles),
    )


class TestDaylightWindow:
    def test_summer_and_winter_windows(self):
        assert daylight_window(space(today=SUMMER_DAY)) == (7, 20)
        assert daylight_window(space(today=WINTER_DAY)) == (8, 18)

    def test_season_selector_wins_over_today(self):
        assert daylight_window(space(today=SUMMER_DAY, season="winter")) == (8, 18)
        assert daylight_window(space(today=WINTER_DAY, season="summer")) == (7, 20)

    def test_shoulder_months(self):
        assert daylight_window(space(today=date(2026, 4, 1))) == (8, 19)

    def test_northern_hemisphere_flips_the_months(self):
        s = space(today=date(2026, 6, 21), latitude=40.4)
        assert daylight_window(s) == (7, 20)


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


class TestSunHoursAt:
    def test_open_ground_gets_the_whole_day(self):
        s = shaded_space([], [])
        h = sun_hours_at(s, 100, 100)
        assert (h.start, h.end) == (7, 20)
        assert h.direct == 13 and h.under_cloth == 0 and h.effective == 13
        assert h.covered_by == ()

    def test_founders_example_3_direct_plus_4_under_half_cloth_is_5(self):
        # summer 7-20; a wall blocks 7-13 (6 h); a 50 % cloth covers 13-17
        # (4 h); the last 3 h (17-20) are direct sun -> 3 + 4 x 0.5 = 5
        s = shaded_space([], [wall(7, 13), cloth(50, 13, 17, id="c1")])
        h = sun_hours_at(s, 100, 100)
        assert h.direct == 3
        assert h.under_cloth == 4
        assert h.effective == 5
        assert h.covered_by == ("w1", "c1")
        assert h.light == (0, 0, 0, 0, 0, 0, 0.5, 0.5, 0.5, 0.5, 1, 1, 1)

    def test_a_point_outside_the_rect_is_not_shaded(self):
        s = shaded_space([], [wall(7, 20, x_cm=0, y_cm=0, width_cm=100, length_cm=100)])
        assert sun_hours_at(s, 150, 50).effective == 13
        assert sun_hours_at(s, 100, 100).effective == 0  # edges count as inside

    def test_hours_outside_daylight_do_not_count(self):
        s = shaded_space([], [wall(20, 24)])
        assert sun_hours_at(s, 50, 50).effective == 13

    def test_two_cloths_stack(self):
        s = shaded_space([], [cloth(50), cloth(50, id="c2")])
        assert sun_hours_at(s, 50, 50).effective == pytest.approx(13 * 0.25)


class TestLowSun:
    def test_founder_example_tomato_under_a_wall(self):
        # tomato needs 6 h; a wall blocks 7-16 -> 4 h left (16-20)
        tom = placement("tomato", 100, 100)
        issues = compute_issues(shaded_space([tom], [wall(7, 16)]))
        (i,) = issues
        assert i.kind == "low_sun"
        assert i.severity == "warn"
        assert i.type_label == "Poco sol"
        assert i.confidence == "Estimado"
        assert i.placement_ids == ("tomato", "tomato")
        assert i.message == (
            "El tomate necesita 6 h de sol y acá le llegan unas 4. "
            "Movelo fuera de la sombra de la pared, a un lugar con más sol."
        )
        assert i.params["effective_h"] == "4"
        assert i.params["min_h"] == "6"

    def test_almost_no_sun_is_critical(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [wall(7, 18)]))
        assert i.severity == "crit"  # 2 h < half of the 6 it needs

    def test_enough_sun_is_quiet(self):
        mint = placement("mint", 100, 100)  # partial: needs 3 h
        assert compute_issues(shaded_space([mint], [wall(7, 16)])) == []

    def test_plant_outside_the_shade_is_quiet(self):
        tom = placement("tomato", 300, 300)
        assert compute_issues(shaded_space([tom], [wall(7, 20)])) == []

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
        # 4 h under 65 % cloth (1.4 h) + 4 h direct (16-20) -> 5.4 -> "5,5"
        (i,) = compute_issues(shaded_space([tom], [wall(7, 12), cloth(65, 12, 16)]))
        assert "le llegan unas 5,5." in i.message

    def test_feminine_plant_copy(self):
        lav = placement("lavender", 100, 100)
        (i,) = compute_issues(shaded_space([lav], [wall(7, 18, kind="tree")]))
        assert i.message.startswith("La lavanda necesita 6 h de sol y acá le llegan unas 2.")
        assert "Movela fuera de la sombra del árbol del vecino" in i.message

    def test_roof_phrase(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [wall(7, 20, kind="roof")]))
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
            "y le siguen llegando unas 6,5 h de sol, le alcanza."
        )

    def test_light_cloth_over_tomato_in_summer_is_a_plus(self):
        tom = placement("tomato", 100, 100)
        (i,) = compute_issues(shaded_space([tom], [cloth(35, 13, 18)]))
        assert i.kind == "shade_helps"
        assert i.message.startswith("El tomate está bajo la media sombra: en verano lo protege")

    def test_heavy_cloth_over_tomato_is_not_praised(self):
        tom = placement("tomato", 100, 100)
        # 80 % for 3 h at siesta: 10 h direct + 0.6 -> enough, but too heavy
        assert compute_issues(shaded_space([tom], [cloth(80, 13, 16)])) == []

    def test_no_praise_out_of_summer(self):
        mint = placement("mint", 100, 100)
        assert compute_issues(shaded_space([mint], [cloth(35)], today=WINTER_DAY)) == []


class TestNoObstaclesNoChange:
    def test_space_without_obstacles_has_an_empty_tuple(self):
        assert space().obstacles == ()

    def test_obstacle_issues_go_after_pair_issues(self):
        a = placement("tomato", 100, 100)
        b = placement("mint", 120, 100)  # overlaps the tomato: crowding first
        issues = compute_issues(shaded_space([a, b], [wall(7, 16)]))
        assert [i.kind for i in issues] == ["crowding", "invasive", "low_sun"]
