"""Unit tests for the sun math: hemisphere derivation, solstice dates, noon
elevation and shadow length — southern and northern hemispheres."""

from dataclasses import replace
from datetime import date

import pytest

from saphi_rules import (
    effective_latitude,
    hemisphere,
    noon_elevation,
    season_date,
    shadow_len,
)

from .factories import space


class TestHemisphere:
    def test_latitude_sign_wins(self):
        assert hemisphere(space(latitude=-32.9)) == "south"
        assert hemisphere(space(latitude=40.4)) == "north"
        assert hemisphere(space(latitude=0)) == "north"  # JS: lat < 0 -> south

    def test_manual_fallback_without_latitude(self):
        assert hemisphere(space(latitude=None, hemisphere="south")) == "south"
        assert hemisphere(space(latitude=None, hemisphere="north")) == "north"

    def test_effective_latitude_defaults(self):
        assert effective_latitude(space(latitude=None, hemisphere="south")) == -34.6
        assert effective_latitude(space(latitude=None, hemisphere="north")) == 40.4


class TestSeasonDate:
    def test_solstices_southern(self):
        s = space(latitude=-32.9)
        assert season_date(replace(s, season="winter")) == date(2026, 6, 21)
        assert season_date(replace(s, season="summer")) == date(2026, 12, 21)

    def test_solstices_northern(self):
        s = space(latitude=40.4)
        assert season_date(replace(s, season="winter")) == date(2026, 12, 21)
        assert season_date(replace(s, season="summer")) == date(2026, 6, 21)

    def test_today(self):
        assert season_date(space(season="today")) == date(2026, 12, 10)


class TestNoonElevation:
    def test_mendoza_seasons(self):
        s = space(latitude=-32.9)
        winter = noon_elevation(replace(s, season="winter"))
        summer = noon_elevation(replace(s, season="summer"))
        today = noon_elevation(s)
        assert winter == pytest.approx(33.7, abs=0.2)
        assert summer == pytest.approx(80.5, abs=0.2)
        assert today == pytest.approx(80.1, abs=0.3)  # fixture ground truth
        assert winter < today < summer

    def test_northern_summer_is_high(self):
        s = space(latitude=40.4, season="summer")
        assert noon_elevation(s) == pytest.approx(73.0, abs=0.5)

    def test_clamped_to_minimum(self):
        s = space(latitude=-80, season="winter")
        assert noon_elevation(s) == 5


class TestShadowLen:
    def test_rounding_and_scaling(self):
        s = space(latitude=-32.9, season="summer")
        assert shadow_len(0, s) == 0
        # tan(80.5°) ≈ 6 -> a 200 cm plant casts ~33 cm in midsummer.
        assert shadow_len(200, s) == pytest.approx(33, abs=2)
        # Winter sun is low: shadows are much longer.
        w = replace(s, season="winter")
        assert shadow_len(200, w) == pytest.approx(300, abs=10)
        assert shadow_len(200, w) > shadow_len(200, s)
