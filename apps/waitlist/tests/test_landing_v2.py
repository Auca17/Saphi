"""Landing v2: a short scroll story with growing roots.

Pins the founder brief for the public landing (/, /v/<slug>/, /l/<slug>/):
an Android download CTA in the hero that jumps to the end, one continuous
root system drawn by scroll (CSS scroll timeline + JS fallback, fully drawn
under reduced motion), indirect problem captions, framed product mockups,
the install flow with a two-step fallback sheet, and the iOS waitlist that
moved to the end. The BUILD.md copy pins stay in test_landing_art.py.
"""

import gzip
import re
from pathlib import Path

import pytest

from apps.waitlist.landing_art import (
    NARROW,
    STEMS,
    WIDE,
    WIDE_XMIN,
    beat_styles,
    caption_tips,
    roots_svg,
    segments,
)
from apps.waitlist.models import Nursery, Signup
from saphi_art.render import W as CELL_W
from saphi_art.scene import _PLANTS

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
CSS = (ROOT / "static/css/public.css").read_text(encoding="utf-8")
PUBLIC_JS = (ROOT / "static/js/public.js").read_text(encoding="utf-8")
INSTALL_JS = (ROOT / "static/js/install_prompt.js").read_text(encoding="utf-8")

VALID = {
    "name": "María",
    "whatsapp": "261 555 1234",
    "country": "AR",
    "zone": "capital",
    "space_type": "patio",
    "consent": "on",
}


@pytest.fixture
def nursery(db):
    return Nursery.objects.create(name="Vivero Los Álamos", slug="alamos", zone="maipu")


@pytest.fixture
def html(client):
    return client.get("/").content.decode()


def section(html, marker):
    """The markup of the <section> that contains `marker`."""
    at = html.index(marker)
    start = html.rindex("<section", 0, at)
    return html[start : html.index("</section>", at)]


class TestAndroidCta:
    def test_hero_cta_jumps_to_the_download_section(self, html):
        hero = section(html, "<h1")
        link = re.search(r'<a[^>]*href="#descargar"[^>]*>([\s\S]*?)</a>', hero)
        assert link and "Descargar para Android" in link.group(1)

    def test_final_section_has_the_big_install_button(self, html):
        final = section(html, 'id="descargar"')
        assert re.search(r"<button[^>]*data-install-app[^>]*>[\s\S]*Descargar para Android", final)

    def test_download_section_comes_last_before_the_footer(self, html):
        assert html.index('id="descargar"') > html.index('class="lv-turn')
        assert html.index('id="descargar"') < html.index('class="foot"')


class TestInstallFallback:
    def test_two_step_sheet_is_rendered_hidden(self, html):
        m = re.search(r'<div[^>]*id="install-help"[^>]*>', html)
        assert m and "hidden" in m.group(0)
        sheet = html[m.start() : html.index("</div>", html.index("</ol>", m.start()))]
        assert "Agregar a pantalla de inicio" in sheet
        steps = re.search(r"<ol[\s\S]*?</ol>", sheet).group(0)
        assert steps.count("<li") == 2
        assert re.search(r"<button[^>]*data-install-close", sheet)

    def test_script_uses_the_captured_prompt_or_opens_the_sheet(self):
        assert "data-install-app" in INSTALL_JS
        assert "install-help" in INSTALL_JS
        # the landing CTA reuses the same deferred beforeinstallprompt
        assert re.search(r"beforeinstallprompt[\s\S]*preventDefault", INSTALL_JS)
        assert re.search(r"\.prompt\s*\(", INSTALL_JS)

    def test_landing_capture_runs_before_the_moment_of_value_gate(self):
        """The one-time card waits for a moment of value; the landing
        button must not: its handler is wired before that early return."""
        cta = INSTALL_JS.index("data-install-app")
        gate = INSTALL_JS.index("no moment of value yet")
        assert cta < gate


class TestIosWaitlist:
    def test_ios_note_sits_in_the_final_section_with_the_form(self, html):
        final = section(html, 'id="descargar"')
        assert "iPhone: muy pronto" in final
        assert 'id="signup-box"' in final
        assert final.index("Descargar para Android") < final.index('id="signup-box"')

    def test_waitlist_collapses_behind_one_button(self, html):
        d = re.search(r'<details class="lv-notify"[^>]*>[\s\S]*?</details>', html).group(0)
        assert "open" not in d[: d.index(">")]
        summary = re.search(r"<summary[\s\S]*?</summary>", d).group(0)
        assert "Avisame cuando salga para iPhone" in summary
        assert 'id="signup-box"' in d

    def test_signup_stays_the_first_form(self, html):
        first = html.index("<form")
        assert first > html.index('class="lv-notify"')
        assert 'name="whatsapp"' in html[first : html.index("</form>", first)]

    def test_disclosure_opens_after_a_post(self, client):
        html = client.post("/", {"name": ""}).content.decode()
        assert re.search(r'<details class="lv-notify" open', html)
        assert "Decinos tu nombre." in html

    def test_disclosure_opens_after_an_htmx_success(self):
        assert re.search(r"htmx:afterSwap[\s\S]*lv-notify[\s\S]*\.open = true", PUBLIC_JS)

    def test_waitlist_still_posts_from_the_landing(self, client):
        response = client.post("/", VALID, headers={"HX-Request": "true"})
        assert response.status_code == 200
        assert "¡Listo!" in response.content.decode()
        assert Signup.objects.count() == 1

    def test_full_post_rerenders_the_story_with_the_success(self, client):
        html = client.post("/", VALID).content.decode()
        assert 'class="success"' in html
        assert 'id="descargar"' in html


class TestVariants:
    @pytest.mark.parametrize("prefix,source", [("v", "qr"), ("l", "link")])
    def test_nursery_variants_render_the_story(self, client, nursery, prefix, source):
        html = client.get(f"/{prefix}/alamos/").content.decode()
        assert "Te lo recomienda Vivero Los Álamos" in html
        assert 'class="lv-roots' in html
        assert 'id="descargar"' in html
        assert html.index("Te lo recomienda") < html.index("<h1")

    def test_nursery_variant_posts_to_its_own_path(self, client, nursery):
        html = client.get("/v/alamos/").content.decode()
        assert 'hx-post="/v/alamos/"' in html
        client.post("/v/alamos/", VALID)
        assert Signup.objects.get().nursery == nursery


LAYOUTS = ("narrow", "wide")


def _r(p):
    return (round(p[0]), round(p[1]))


class TestRoots:
    def test_one_ground_per_layout(self, html):
        assert html.count('class="lv-roots-art') == 2
        for name in LAYOUTS:
            svg = re.search(
                rf'<svg[^>]*class="lv-roots-art lv-roots-{name}"[\s\S]*?</svg>', html
            ).group(0)
            assert svg.count('class="r') >= 60
            assert 'pathLength="1"' in svg
            assert "<image" not in svg and "<script" not in svg

    def test_taproots_start_at_the_hero_plant_stems(self):
        """The patio and the roots share units: each stem is where the
        scene draws the plant (cell-left + half the scaled cell)."""
        scene_stems = sorted(round(x + CELL_W * s / 2, 1) for _, _, x, s in _PLANTS)
        assert sorted(STEMS.values()) == scene_stems
        for name in LAYOUTS:
            starts = {_r(seg.start) for seg in segments(name)}
            for x in STEMS.values():
                assert (round(x), 0) in starts, (name, x)

    @pytest.mark.parametrize("name", LAYOUTS)
    def test_one_continuous_system(self, name):
        """Every stroke starts at a stem on the soil line or on a point an
        earlier stroke reached: nothing floats in the soil."""
        stems = {(round(x), 0) for x in STEMS.values()}
        reached = set()
        for seg in segments(name):
            assert _r(seg.start) in stems | reached, seg.d
            reached.add(_r(seg.start))
            reached.add(_r(seg.end))

    @pytest.mark.parametrize("name", LAYOUTS)
    def test_roots_taper_to_hairlines(self, name):
        segs = segments(name)
        for prev, seg in zip(segs, segs[1:], strict=False):
            if _r(seg.start) == _r(prev.end) and "h" not in seg.cls.split():
                assert seg.width <= prev.width + 1e-6, (prev.d, seg.d)
        assert max(s.width for s in segs) >= 4  # thick at the top
        assert min(s.width for s in segs) <= 0.5  # hairline at the tips
        classes = {c for s in segs for c in s.cls.split()}
        assert {"s", "h"} <= classes  # secondary rootlets and root hairs

    @pytest.mark.parametrize("name", LAYOUTS)
    def test_each_caption_is_where_a_root_tip_arrives(self, name):
        ends = {_r(seg.end) for seg in segments(name)}
        tips = caption_tips(name)
        assert len(tips) == 4
        for tip in tips:
            assert _r(tip) in ends

    @pytest.mark.parametrize("lay", (NARROW, WIDE))
    def test_two_root_systems_tangle_at_the_knot(self, lay):
        kx, ky = lay.knot
        near = {"a": 0, "b": 0}
        for seg in segments(lay.name):
            for x, y in (seg.start, seg.end):
                if (x - kx) ** 2 + (y - ky) ** 2 < 44**2:
                    near["b" if "b" in seg.cls.split() else "a"] += 1
        assert near["a"] >= 4 and near["b"] >= 4, near
        assert 'class="lv-knot"' in roots_svg(lay.name)

    def test_captions_sit_at_their_tips_in_both_layouts(self):
        styles = beat_styles()
        assert len(styles) == 5
        for st in styles:
            for var in ("--nx", "--ny", "--nw", "--wx", "--wy", "--ww"):
                assert var + ":" in st

    def test_wide_ground_fades_into_the_page(self):
        """No hard rectangle: the wide ground dips under the hero copy,
        feathers out on the sides and fades at the bottom."""
        svg = roots_svg("wide")
        assert 'mask="url(#lv-feather-wide)"' in svg
        assert "stop-opacity:0" in svg
        assert svg.count("<ellipse") >= 20  # pebbles
        assert abs(WIDE.xmin - WIDE_XMIN) < 1e-9
        # the patio is the right 58% of the wide ground
        assert abs(360 / WIDE.width - 0.58) < 0.001

    def test_scroll_timeline_with_js_fallback(self):
        assert "animation-timeline" in CSS
        assert "view-timeline" in CSS
        assert re.search(r"@keyframes\s+root-draw\s*\{[^}]*stroke-dashoffset", CSS)
        assert "@supports (animation-timeline" in CSS
        # fallback: only when the timeline is unsupported, only while visible
        assert re.search(r"CSS\.supports\([^)]*animation-timeline", PUBLIC_JS)
        assert "IntersectionObserver" in PUBLIC_JS
        assert "requestAnimationFrame" in PUBLIC_JS

    def test_never_scroll_jacks(self):
        for js in (PUBLIC_JS, INSTALL_JS):
            assert "wheel" not in js
            assert "scrollTo(" not in js

    def test_roots_are_drawn_by_default(self):
        """Without JS and without scroll timelines the roots show drawn:
        only the @supports block or the JS class hides them first."""
        base = re.search(r"\.lv-roots-art \.r\s*\{([^}]*)\}", CSS).group(1)
        assert "stroke-dashoffset" not in base or "stroke-dashoffset: 0" in base


class TestReducedMotion:
    def test_reduced_motion_draws_the_roots_and_stops_parallax(self):
        blocks = re.findall(r"@media \(prefers-reduced-motion: reduce\)\s*\{([\s\S]*?)\n\}", CSS)
        body = "\n".join(blocks)
        assert ".lv-root" in body
        assert "stroke-dashoffset: 0" in body
        assert "animation: none" in body

    def test_scroll_animations_gated_on_no_preference(self):
        at = CSS.index("@supports (animation-timeline")
        assert "prefers-reduced-motion: no-preference" in CSS[at : at + 400]

    def test_js_fallback_respects_reduced_motion(self):
        assert "prefers-reduced-motion" in PUBLIC_JS


class TestStory:
    def test_five_indirect_captions(self, html):
        story = section(html, 'class="lv-beats')
        beats = re.findall(r'<li class="lv-beat[\s\S]*?</li>', story)
        assert len(beats) == 5
        text = " ".join(re.sub(r"<[^>]+>", " ", b) for b in beats)
        for word in ("Zonda", "granizo", "helada", "raíces", "sombra"):
            assert word in text

    def test_captions_are_one_short_line(self, html):
        story = section(html, 'class="lv-beats')
        for cap in re.findall(r'<p class="lv-cap">([\s\S]*?)</p>', story):
            assert len(cap.strip()) <= 60, cap

    def test_no_ai_slop_copy(self, html):
        visible = re.sub(r"<(script|style)[\s\S]*?</\1>", "", html)
        for word in ("Descubrí", "descubrí", "Potenciá", "potenciá", "Revolucion", "🌱"):
            assert word not in visible


class TestTurnMockups:
    def test_three_framed_mockups_carry_the_benefit_titles(self, html):
        turn = section(html, 'class="lv-turn')
        assert turn.count('class="lv-mock') >= 3
        for title in (
            "Tu espacio a escala",
            "Avisos de granizo, Zonda y helada",
            "Qué sembrar cada mes",
        ):
            assert title in turn

    def test_sandbox_mock_shows_the_overlap_and_the_roots_control(self, html):
        turn = section(html, 'class="lv-turn')
        assert "Ver raíces" in turn
        assert 'class="lv-fp lv-fp-move' in turn
        assert "entran los dos" in turn

    def test_alert_and_sheet_mocks_reuse_the_real_art(self, html):
        turn = section(html, 'class="lv-turn')
        assert "wx-haild" in turn  # the real hail icon
        assert 'class="fday alert"' in turn  # the real forecast day chip
        stages = re.search(r'<ol class="lv-stages"[\s\S]*?</ol>', turn).group(0)
        assert stages.count("<svg") == 4  # the real tomato art, brote -> cosecha


class TestCraft:
    def test_desktop_uses_real_columns(self):
        assert re.search(r"\.app\.pub-landing\s*\{[^}]*max-width:\s*none", CSS)
        assert re.search(r"@media \(min-width: \d+(px|em)\)", CSS)
        assert re.search(r"\.lv-hero\s*\{[^}]*grid-template-columns", CSS)
        # 42 / 58 split: the wide roots layout maps the patio onto 58%
        assert "grid-template-columns: 42% 58%" in CSS
        # the patio is cropped at its soil line; the ground below is ours
        assert re.search(r"\.lv-hero \.patio\s*\{[^}]*aspect-ratio:\s*360 / 141", CSS)

    def test_no_external_requests(self, html):
        assert "<img" not in html
        assert not re.search(r'(src|href)="(https?:)?//', html)
        assert "url(http" not in CSS and "@import" not in CSS

    def test_landing_scripts_stay_light(self, html):
        assert "js/public.js" in html
        payload = PUBLIC_JS.encode() + INSTALL_JS.encode()
        assert len(gzip.compress(payload, compresslevel=9)) < 8 * 1024

    def test_wind_pauses_off_screen(self):
        assert re.search(r"\.is-off[^{]*\{[^}]*animation-play-state:\s*paused", CSS)
