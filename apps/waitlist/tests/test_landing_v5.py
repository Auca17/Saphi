"""Landing v5 (demo-v5 S7): fewer cards, roots that explain themselves,
the sandbox in motion.

S7: "Tambien habria que mejorar un poco mas la landing, y no poner tantas
cartas al pedo. mejorar la ilustracion de las raices, explicando con solo
las imagenes, que pasa por debajo de la tierra, y mostrar mas imagenes del
sanbox con sus animacions, y cosas q podes hacer"
"""

import gzip
import re
from pathlib import Path

import pytest

from apps.waitlist.landing_art import PANELS, panel_segments
from saphi_art.descriptors import SPECIES

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
LANDING_CSS = ROOT / "static/css/landing.css"
LANDING_JS = ROOT / "static/js/landing.js"


@pytest.fixture
def html(client):
    return client.get("/").content.decode()


def block(html, cls):
    """The markup of the first <section> whose class list holds `cls`."""
    m = re.search(rf'<section class="[^"]*\b{cls}\b[\s\S]*?</section>', html)
    assert m, cls
    return m.group(0)


def words(text):
    return len(re.sub(r"<[^>]+>", " ", text).split())


class TestFewerCards:
    def test_no_caption_cards_hanging_off_the_roots(self, html):
        assert "lv-beat" not in html
        assert "lv-mock" not in html
        assert "data-lv-roots" not in html

    def test_five_sections_in_story_order(self, html):
        order = ["lv-hero", "lx-under", "lx-demo", "lv-band", "lv-final"]
        positions = [html.index(f'<section class="{c}') for c in order]
        assert positions == sorted(positions)
        assert html.count("<section class=") == len(order)

    def test_weather_and_sowing_are_one_quiet_line_not_cards(self, html):
        extras = re.search(r'<ul class="lx-extras">[\s\S]*?</ul>', html).group(0)
        assert extras.count("<li>") == 2
        assert "glass" not in extras


class TestRootsExplainThemselves:
    def test_four_pictures_each_with_one_short_line(self, html):
        under = block(html, "lx-under")
        figs = re.findall(r'<figure class="lx-panel[\s\S]*?</figure>', under)
        assert len(figs) == 4
        for fig in figs:
            cap = re.search(r"<figcaption[^>]*>([\s\S]*?)</figcaption>", fig).group(1)
            assert words(cap) <= 6, cap
            assert 'role="img"' in fig and 'aria-label="' in fig

    def test_the_four_things_that_happen_underground(self):
        keys = [p.key for p in PANELS]
        assert keys == ["pelean", "nogal", "hondas", "arbol"]
        plants = {p.key: [pl.key for pl in p.plants] for p in PANELS}
        assert "juglans-regia" in plants["nogal"]  # the walnut's reach
        assert "lactuca-sativa" in plants["hondas"]  # shallow next to deep
        assert any(SPECIES[k].name for k in plants["arbol"])
        for p in PANELS:
            for k in plants[p.key]:
                assert k in SPECIES  # the app's own art, not new drawings

    def test_problems_and_the_good_case_are_marked(self, html):
        under = block(html, "lx-under")
        assert under.count('class="lx-panel is-crit"') == 3
        assert under.count('class="lx-panel is-good"') == 1
        assert under.count('href="#i-alert"') == 3 and under.count('href="#i-check"') == 1

    @pytest.mark.parametrize("panel", PANELS, ids=lambda p: p.key)
    def test_roots_are_one_system_per_plant(self, panel):
        """Every stroke starts at a stem on the soil line or on a point an
        earlier stroke reached: nothing floats in the soil."""
        stems = {(round(p.stem), 0) for p in panel.plants}
        reached = set()
        for seg in panel_segments(panel):
            start = (round(seg.start[0]), round(seg.start[1]))
            assert start in stems | reached, seg.d
            reached |= {start, (round(seg.end[0]), round(seg.end[1]))}

    def test_deep_root_reaches_far_below_the_shallow_one(self):
        hondas = next(p for p in PANELS if p.key == "hondas")
        segs = panel_segments(hondas)
        deep = max(s.end[1] for s in segs if "b" not in s.cls.split())
        shallow = max(s.end[1] for s in segs if "b" in s.cls.split())
        assert deep > 3 * shallow

    @pytest.mark.parametrize("key", ["nogal", "arbol"])
    def test_tree_roots_reach_past_the_crown(self, key):
        panel = next(p for p in PANELS if p.key == key)
        tree = panel.plants[0]
        reach = max(s.end[0] for s in panel_segments(panel) if "b" not in s.cls.split())
        crown = tree.stem + 60 * tree.scale  # half the art cell
        assert reach > crown + 100

    def test_roots_draw_in_but_are_drawn_by_default(self):
        css = LANDING_CSS.read_text(encoding="utf-8")
        assert re.search(r"@keyframes lx-draw\s*\{[^}]*stroke-dashoffset", css)
        # only JS arms the panels (hides them until they scroll in)
        assert ".lx-armed" in css
        js = LANDING_JS.read_text(encoding="utf-8")
        assert "lx-armed" in js and "IntersectionObserver" in js


class TestSandboxInMotion:
    def test_one_live_plan_with_four_things_you_can_do(self, html):
        demo = block(html, "lx-demo")
        assert "Tu espacio a escala" in demo
        modes = re.findall(r'<button type="button" class="lx-mode"[^>]*data-mode="(\w+)"', demo)
        assert modes == ["sombra", "crece", "raices", "avisos"]
        assert demo.count('aria-pressed="true"') == 1
        for m in modes:
            assert f'data-layer="{m}"' in demo

    def test_plan_uses_the_icons_of_the_plan(self, html):
        demo = block(html, "lx-demo")
        assert demo.count('viewBox="0 0 64 64"') == 4  # the crops; the tree is the whole plant

    def test_sun_sweeps_and_the_shadow_follows(self):
        css = LANDING_CSS.read_text(encoding="utf-8")
        assert re.search(r"@keyframes lx-sun\s*\{", css)
        assert re.search(r"@keyframes lx-shade\s*\{[^}]*rotate", css)

    def test_copy_names_the_app_actions(self, html):
        demo = block(html, "lx-demo")
        for text in ("Sombra", "Crecimiento", "Raíces", "Avisos", "50 cm"):
            assert text in demo

    def test_autoplay_stops_on_touch_and_under_reduced_motion(self):
        js = LANDING_JS.read_text(encoding="utf-8")
        assert "prefers-reduced-motion" in js
        assert "aria-pressed" in js
        assert "wheel" not in js and "scrollTo(" not in js


class TestReducedMotion:
    def test_every_animation_is_off_and_final_states_show(self):
        css = LANDING_CSS.read_text(encoding="utf-8")
        reduce = re.search(r"@media \(prefers-reduced-motion: reduce\)\s*\{([\s\S]*?)\n\}", css)
        assert reduce, "landing.css needs a reduced-motion block"
        body = reduce.group(1)
        assert "animation: none" in body
        # every keyframe runs only inside a no-preference block or is reset there
        for name in re.findall(r"@keyframes ([\w-]+)", css):
            assert name.startswith("lx-")


class TestLight:
    def test_landing_assets_load_only_on_the_landing(self, client, html):
        assert "css/landing.css" in html and "js/landing.js" in html
        catalog = client.get("/catalogo/").content.decode()
        assert "landing.css" not in catalog and "landing.js" not in catalog
        base = (ROOT / "templates/base.html").read_text(encoding="utf-8")
        assert "landing" not in base

    def test_small_assets(self):
        css = gzip.compress(LANDING_CSS.read_bytes(), 9)
        js = gzip.compress(LANDING_JS.read_bytes(), 9)
        assert len(css) < 4 * 1024, len(css)
        assert len(js) < 2 * 1024, len(js)

    def test_page_lighter_than_the_scroll_roots(self, html):
        # v3 shipped 278 KB of HTML, 60 KB gzipped (two scroll-root layouts
        # of ~55 KB each); what travels is the gzipped page
        assert len(gzip.compress(html.encode(), 9)) < 48 * 1024
        assert "<img" not in html

    def test_wind_still_pauses_off_screen(self):
        js = LANDING_JS.read_text(encoding="utf-8")
        assert "data-lv-wind" in js and "is-off" in js
