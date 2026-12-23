"""Ground zones: L-shaped plots, pools and patios in the area, the outline,
the free soil, the suggested spot and the "no soil" finding."""

from dataclasses import replace

import pytest

from saphi_rules import (
    Zone,
    compute_issues,
    find_free_spot,
    free_soil,
    is_soil,
    terrain_area_m2,
    terrain_outline,
    zone_at,
)
from saphi_rules.tests.factories import placement, space


def zone(kind, x, y, w, length, rnd=False, zid="z"):
    return Zone(id=zid, kind=kind, x_cm=x, y_cm=y, width_cm=w, length_cm=length, round=rnd)


def zoned(*zones, **kw):
    return replace(space(**kw), zones=tuple(zones))


CORNER = zone("out", 200, 0, 200, 200)


class TestShape:
    def test_an_l_loses_its_corner(self):
        assert terrain_area_m2(400, 400, [CORNER]) == 12
        assert terrain_outline(400, 400, [CORNER]) == [
            [(0, 0), (200, 0), (200, 200), (400, 200), (400, 400), (0, 400)]
        ]

    def test_a_rectangle_keeps_its_four_corners(self):
        assert terrain_outline(400, 300, []) == [[(0, 0), (400, 0), (400, 300), (0, 300)]]

    def test_overlapping_cuts_are_counted_once(self):
        assert terrain_area_m2(400, 400, [CORNER, zone("out", 100, 0, 200, 200)]) == 10

    def test_a_hole_is_its_own_loop(self):
        loops = terrain_outline(400, 400, [zone("out", 100, 100, 100, 100)])
        assert sorted(len(loop) for loop in loops) == [4, 4]

    def test_a_fully_cut_plot_has_no_outline(self):
        everything = [zone("out", 0, 0, 400, 400)]
        assert terrain_outline(400, 400, everything) == []
        assert terrain_area_m2(400, 400, everything) == 0


class TestCover:
    def test_last_drawn_wins_but_outside_always_does(self):
        s = zoned(zone("deck", 0, 0, 400, 400), zone("bed", 100, 100, 100, 100))
        assert zone_at(s, 150, 150).kind == "bed" and is_soil(s, 150, 150)
        assert not is_soil(s, 50, 50)
        s = zoned(CORNER, zone("bed", 0, 0, 400, 400))
        assert zone_at(s, 300, 100).kind == "out"

    def test_a_round_pool_leaves_its_corners_as_soil(self):
        s = zoned(zone("pool", 0, 0, 200, 200, rnd=True))
        assert not is_soil(s, 100, 100)
        assert is_soil(s, 10, 10)


class TestSoil:
    def test_free_soil_only_counts_soil(self):
        got = free_soil(zoned(zone("deck", 0, 0, 400, 200)))
        assert got.pct == 100
        assert got.area_m2 == pytest.approx(8, rel=0.05)

    def test_paved_all_over_has_none(self):
        got = free_soil(zoned(zone("deck", 0, 0, 400, 400)))
        assert (got.pct, got.area_m2) == (0, 0)

    def test_a_new_plant_is_offered_a_spot_on_soil(self):
        s = zoned(zone("pool", 0, 0, 400, 300))
        spot = find_free_spot(s, 60, 60)
        assert spot.y_cm - 30 >= 300


class TestNoSoil:
    def found(self, zone_kind, pot=None):
        s = zoned(
            zone(zone_kind, 0, 0, 200, 200), placements=[placement("lavender", 100, 100, pot=pot)]
        )
        return [i for i in compute_issues(s) if i.kind == "no_soil"]

    @pytest.mark.parametrize("kind", ["out", "pool", "build", "deck", "path"])
    def test_in_the_ground_is_an_error(self, kind):
        (issue,) = self.found(kind)
        assert issue.severity == "crit"
        assert (issue.fix is not None) == (kind in ("deck", "path"))

    @pytest.mark.parametrize("kind,ok", [("deck", True), ("path", True), ("pool", False)])
    def test_a_pot_may_stand_on_a_patio_not_on_water(self, kind, ok):
        assert (self.found(kind, pot=40) == []) is ok

    def test_a_planter_is_fine(self):
        assert self.found("bed") == []
