"""Unit tests for the geometry helpers (r_at, gap_between, snap, clamp,
free_soil, find_free_spot), including the degenerate cases where JS produces
Infinity/NaN instead of raising."""

import math

import pytest

from saphi_rules import (
    Footprint,
    clamp,
    find_free_spot,
    free_soil,
    gap_between,
    r_at,
    snap,
)
from saphi_rules.types import Space

from .factories import placement, space


class TestRAt:
    def test_along_axes(self):
        # A 60x40 ellipse: radius along x is 30, along y is 20.
        assert r_at(60, 40, 10, 0) == pytest.approx(30)
        assert r_at(60, 40, 0, -7) == pytest.approx(20)

    def test_circle_is_constant(self):
        for dx, dy in [(1, 0), (0, 1), (3, 4), (-2, 9)]:
            assert r_at(50, 50, dx, dy) == pytest.approx(25)

    def test_zero_direction(self):
        # JS: d = hypot(0,0) || 1 -> c = s = 0 -> a*b/0 = Infinity.
        assert r_at(60, 40, 0, 0) == math.inf

    def test_zero_size_plant_at_zero_direction(self):
        # JS: 0/0 = NaN.
        assert math.isnan(r_at(0, 0, 0, 0))


class TestGapBetween:
    def test_tangent_and_overlap(self):
        a = Footprint(0, 0, 60, 60)
        assert gap_between(a, Footprint(60, 0, 60, 60)) == pytest.approx(0)
        assert gap_between(a, Footprint(50, 0, 60, 60)) == pytest.approx(-10)
        assert gap_between(a, Footprint(70, 0, 60, 60)) == pytest.approx(10)

    def test_identical_positions_is_minus_infinity(self):
        # JS: r_at(0,0) = inf -> gap = 0 - inf - inf = -inf.
        a = Footprint(30, 30, 60, 60)
        assert gap_between(a, Footprint(30, 30, 60, 60)) == -math.inf

    def test_ellipse_direction_matters(self):
        # 80x20 ellipse: wider than deep, so y-separation is tighter.
        a = Footprint(0, 0, 80, 20)
        b = Footprint(0, 30, 80, 20)
        assert gap_between(a, b) == pytest.approx(30 - 10 - 10)


class TestSnapClamp:
    def test_snap(self):
        assert snap(53, 10) == 50
        assert snap(55, 10) == 60  # Math.round is half-up, not banker's
        assert snap(-55, 10) == -50  # Math.round(-5.5) = -5 in JS

    def test_clamp(self):
        assert clamp(3, 5, 90) == 5
        assert clamp(120, 5, 90) == 90
        assert clamp(45, 5, 90) == 45


class TestFreeSoil:
    def test_empty_space_is_100pct(self):
        fs = free_soil(space(200, 200))
        assert fs.pct == 100
        assert fs.area_m2 == pytest.approx(4.0)

    def test_zero_size_space(self):
        fs = free_soil(space(0, 0, placements=[placement("mint", 0, 0)]))
        assert fs.pct == 100
        assert fs.area_m2 == 0

    def test_full_cover(self):
        # One huge ellipse covers every sample point of a small bed.
        big = placement("mint", 50, 50, sx=400, sy=400)
        fs = free_soil(space(100, 100, placements=[big]))
        assert fs.pct == 0
        assert fs.area_m2 == 0

    def test_zero_size_plant_does_not_crash(self):
        z = placement("mint", 50, 50, sx=0, sy=0)
        fs = free_soil(space(100, 100, placements=[z]))
        assert fs.pct == 100


class TestFindFreeSpot:
    def test_empty_space_starts_at_first_cell(self):
        spot = find_free_spot(space(100, 100), 20, 20)
        assert (spot.x_cm, spot.y_cm, spot.ok) == (10, 10, True)

    def test_skips_occupied_cells(self):
        space_ = space(100, 100, placements=[placement("mint", 10, 10, sx=20, sy=20)])
        spot = find_free_spot(space_, 20, 20)
        assert spot.ok and (spot.x_cm, spot.y_cm) != (10, 10)

    def test_no_room_returns_center_not_ok(self):
        wall = placement("mint", 50, 50, sx=100, sy=100)
        spot = find_free_spot(space(100, 100, placements=[wall]), 20, 20)
        assert (spot.x_cm, spot.y_cm, spot.ok) == (50, 50, False)

    def test_plant_wider_than_space(self):
        spot = find_free_spot(space(100, 100), 200, 20)
        assert spot.ok is False
        assert (spot.x_cm, spot.y_cm) == (50, 50)

    def test_result_snapped_to_cell(self):
        # footprint 25x25 -> probe centers at 12.5, 22.5, ... which snap to 10, 20.
        spot = find_free_spot(space(100, 100), 25, 25)
        assert spot.ok and spot.x_cm % 10 == 0 and spot.y_cm % 10 == 0


class TestSpace:
    def test_defaults_are_mendoza(self):
        s = Space(width_cm=100, length_cm=100)
        assert s.latitude == pytest.approx(-32.89)
        assert s.hemisphere == "south"
        assert s.soil_ph is None
        assert s.orientation_deg == 0
        assert s.cell_size_cm == 10
