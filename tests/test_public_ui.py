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
    return [body for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css_text) if selector in sel]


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
        assert re.search(r"\.patio-art\s*>\s*g\s*>\s*svg[^{]*\{[^}]*animation:\s*sprout", css)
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


class TestCatalogList:
    def test_rows_rise_in_staggered(self, css):
        assert re.search(r"#catalogo-lista\s*>\s*\*[^}]*animation:", css)
        delays = re.findall(
            r"#catalogo-lista\s*>\s*:nth-child\(\d\)[^{]*\{[^}]*animation-delay:",
            css,
        )
        assert len(delays) >= 4

    def test_outgoing_results_dim_while_loading(self, css):
        assert re.search(r"#catalogo-lista\.is-loading[^{]*\{[^}]*opacity:", css)
        assert re.search(r"#catalogo-lista[, \n][^{]*\{[^}]*transition:[^}]*opacity", css)

    def test_filter_pill_has_a_sliding_indicator(self, css):
        assert re.search(r"\.seg::before[^{]*\{[^}]*transition:[^}]*transform", css)
        assert re.search(r"\.seg:has\([^}]*aria-current[^}]*\)::before[^{]*\{[^}]*transform:", css)

    def test_public_js_updates_aria_current_after_swaps(self, js):
        assert "aria-current" in js
        assert "htmx:afterSwap" in js or "htmx:afterRequest" in js

    def test_public_js_flags_loading_state(self, js):
        assert "is-loading" in js


class TestPlantSheet:
    def test_hero_art_is_large_and_named_for_morphing(self, client, plant):
        html = client.get(f"/catalogo/{plant.slug}/").content.decode()
        assert 'class="sh-hero"' in html
        assert "view-transition-name:" in html

    def test_growth_strip_on_sheet(self, client, plant):
        html = client.get(f"/catalogo/{plant.slug}/").content.decode()
        assert "growth-strip" in html

    def test_relation_cards_show_the_paired_plant(self, client, plant):
        html = client.get(f"/catalogo/{plant.slug}/").content.decode()
        assert 'class="rel-art"' in html

    def test_list_art_names_match_the_sheet(self, client, plant):
        html = client.get("/catalogo/").content.decode()
        assert f"view-transition-name:plant-{plant.slug}" in html


class TestGlossPopover:
    def test_dotted_underline_kept_and_tip_styled(self, css):
        assert re.search(r"\.gloss-tip[^{]*\{[^}]*position:", css)

    def test_tip_is_accessible_and_dismissible(self, js):
        assert '"tooltip"' in js
        assert "Escape" in js
        assert "aria-describedby" in js


class TestGlossary:
    def test_no_sticky_az_index_bar(self, css):
        """The A–Z bar was removed with its sticky styling — the letter
        group headers remain but nothing floats over the list."""
        assert not re.search(r"nav\.letters", css)

    def test_category_chips_resync_in_js(self, js):
        assert ".chip" in js and '"cat"' in js

    def test_related_terms_form_a_carousel(self, client, css):
        html = client.get("/glosario/acolchado/").content.decode()
        assert "rel-carousel" in html
        assert re.search(r"\.rel-carousel[^{]*\{[^}]*scroll-snap", css)

    def test_term_page_shows_illustration_for_plant_concepts(self, client):
        html = client.get("/glosario/anual/").content.decode()
        assert 'class="term-art"' in html

    def test_term_heading_and_row_share_a_view_transition_name(self, client):
        detail = client.get("/glosario/anual/").content.decode()
        listing = client.get("/glosario/").content.decode()
        assert "view-transition-name:term-anual" in detail
        assert "view-transition-name:term-anual" in listing

    def test_glossary_pages_join_the_public_surface(self, client):
        for url in ("/glosario/", "/glosario/anual/"):
            html = client.get(url).content.decode()
            assert "css/public.css" in html
            assert "js/public.js" in html
            assert "pub " in html


class TestShareAndStaticPages:
    def test_share_page_joins_the_public_surface(self, client, db):
        from django.contrib.auth import get_user_model

        from apps.share.models import ShareLink
        from apps.spaces.models import Space

        user = get_user_model().objects.create_user("ana@example.com", onboarding="done")
        space = Space.objects.create(user=user, name="Patio", width_cm=400, length_cm=600)
        link = ShareLink.issue(space)
        html = client.get(f"/p/{link.token}/").content.decode()
        assert "css/public.css" in html
        assert 'class="app pub pub-share"' in html

    def test_trio_stats_pop_in_staggered(self, css):
        assert re.search(r"\.trio\s*>\s*div[^{]*\{[^}]*animation:", css)
        assert re.search(r"\.trio\s*>\s*div:nth-child\(2\)[^{]*\{[^}]*animation-delay:", css)

    def test_offline_and_privacy_join_the_public_surface(self, client):
        for url in ("/offline/", "/privacidad/"):
            html = client.get(url).content.decode()
            assert "css/public.css" in html
            assert "pub" in html


@pytest.fixture
def plant(db):
    """A seeded species that has pair relations (migration 0002)."""
    from apps.catalog.models import Plant

    return Plant.objects.get(slug="tomate")
