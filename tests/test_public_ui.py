"""Public-surface delight pass: landing, catalog, glossary, share, offline.

The copy and the experiment invariants stay pinned in
apps/waitlist/tests/test_landing_art.py; this file pins the *craft*:
entrance choreography, focus/toggle feedback, list transitions, the
plant-sheet composition, the glossary index, the share moment and the
cross-document view transitions — all scoped to static/css/public.css
and static/js/public.js so the logged-in shell is untouched.
"""

import gzip
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "static/css/public.css"
JS_PATH = ROOT / "static/js/public.js"

pytestmark = pytest.mark.django_db


@pytest.fixture
def css():
    return CSS_PATH.read_text(encoding="utf-8")


@pytest.fixture
def js():
    return JS_PATH.read_text(encoding="utf-8")


def rules(css_text, selector):
    """Bodies of every rule whose selector list contains `selector`."""
    return [
        body
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css_text)
        if selector in sel
    ]


class TestPayloadBudget:
    """The landing experiment forbids heavy additions: the whole public
    layer (css + js) must stay well under 15 KB gzipped."""

    def test_public_assets_stay_under_15kb_gzipped(self):
        payload = CSS_PATH.read_bytes()
        if JS_PATH.exists():
            payload += JS_PATH.read_bytes()
        assert len(gzip.compress(payload, compresslevel=9)) < 15 * 1024


class TestLandingEntrance:
    def test_view_children_enter_staggered(self, css):
        assert re.search(r"\.pub\s+\.view\s*>\s*\*[^}]*animation:", css)
        # stagger capped ~8 items (see the motion rules)
        delays = re.findall(
            r"\.pub\s+\.view\s*>\s*:nth-child\((\d+)\)\s*\{[^}]*animation-delay:\s*([\d.]+)s",
            css,
        )
        assert len(delays) >= 4
        assert max(int(n) for n, _ in delays) <= 9
        assert max(float(d) for _, d in delays) <= 0.45

    def test_hero_plants_sprout_in_staggered(self, css):
        assert "@keyframes sprout" in css
        assert re.search(
            r"\.patio-art\s*>\s*g\s*>\s*svg[^{]*\{[^}]*animation:\s*sprout", css
        )
        delays = re.findall(
            r"\.patio-art\s*>\s*g\s*>\s*svg:nth-of-type\(\d\)\s*\{[^}]*animation-delay:\s*([\d.]+)s",
            css,
        )
        assert len(delays) >= 4, "the five plants should sprout one by one"
        assert sorted(set(delays)) == sorted(delays)

    def test_hero_scene_fades_up(self, css):
        assert re.search(r"\.patio[^{]*\{[^}]*animation:", css)

    def test_reco_pill_pops_in(self, css):
        assert re.search(r"\.reco[^{]*\{[^}]*animation:", css)


class TestFormFeedback:
    def test_fields_get_a_focus_glow(self, css):
        bodies = rules(css, ".field input:focus")
        assert any("box-shadow" in b for b in bodies)

    def test_fields_transition_their_state(self, css):
        bodies = rules(css, ".field input")
        assert any("transition" in b for b in bodies)

    def test_dial_pill_shares_the_glow(self, css):
        bodies = rules(css, ".dial-wrap:focus-within .dial")
        assert any("box-shadow" in b for b in bodies)

    def test_interest_chips_pop_on_check(self, css):
        assert "@keyframes chip-pop" in css
        bodies = rules(css, ".choices input:checked + .opt")
        assert any("animation" in b for b in bodies)

    def test_consent_check_pops_on_check(self, css):
        bodies = rules(css, ".consent input:checked")
        assert any("animation" in b for b in bodies)


class TestSuccessMoment:
    def test_seedling_gets_a_glow_bloom(self, css):
        assert re.search(r"\.sg-seq::before[^{]*\{[^}]*animation:", css)

    def test_success_text_follows_the_growth(self, css):
        assert re.search(r"\.success\s+>\s*\*[^{]*\{[^}]*animation:", css)
