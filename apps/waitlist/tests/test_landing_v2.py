"""Landing v2: install flow, waitlist placement and page craft.

Pins the founder brief for the public landing (/, /v/<slug>/, /l/<slug>/):
an Android download CTA in the hero that jumps to the end, the install
flow with a two-step fallback sheet, and the iOS waitlist that moved to
the end. The scroll-drawn root story was replaced in v5 by the underground
panels (test_landing_v5.py). The BUILD.md copy pins stay in test_landing_art.py.
"""

import gzip
import re
from pathlib import Path

import pytest

from apps.waitlist.models import Nursery, Signup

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
        assert final.index("data-install-app") < final.index('id="signup-box"')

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
        assert 'class="lx-panels"' in html and "data-lx-demo" in html
        assert 'id="descargar"' in html
        assert html.index("Te lo recomienda") < html.index("<h1")

    def test_nursery_variant_posts_to_its_own_path(self, client, nursery):
        html = client.get("/v/alamos/").content.decode()
        assert 'hx-post="/v/alamos/"' in html
        client.post("/v/alamos/", VALID)
        assert Signup.objects.get().nursery == nursery


class TestStory:
    def test_no_ai_slop_copy(self, html):
        visible = re.sub(r"<(script|style)[\s\S]*?</\1>", "", html)
        for word in ("Descubrí", "descubrí", "Potenciá", "potenciá", "Revolucion", "🌱"):
            assert word not in visible


class TestCraft:
    def test_desktop_uses_real_columns(self):
        assert re.search(r"\.app\.pub-landing\s*\{[^}]*max-width:\s*none", CSS)
        assert re.search(r"@media \(min-width: \d+(px|em)\)", CSS)
        assert re.search(r"\.lv-hero\s*\{[^}]*grid-template-columns", CSS)

    def test_never_scroll_jacks(self):
        for js in (PUBLIC_JS, INSTALL_JS):
            assert "wheel" not in js
            assert "scrollTo(" not in js

    def test_no_external_requests(self, html):
        assert "<img" not in html
        # rel=canonical names the page's own URL for search engines; nothing
        # is fetched from it, so it is the one absolute href allowed.
        fetched = re.sub(r'<link rel="canonical" href="[^"]*">', "", html)
        assert not re.search(r'(src|href)="(https?:)?//', fetched)
        assert "url(http" not in CSS and "@import" not in CSS

    def test_landing_scripts_stay_light(self, html):
        assert "js/public.js" in html
        payload = PUBLIC_JS.encode() + INSTALL_JS.encode()
        assert len(gzip.compress(payload, compresslevel=9)) < 8 * 1024

    def test_wind_pauses_off_screen(self):
        assert re.search(r"\.is-off[^{]*\{[^}]*animation-play-state:\s*paused", CSS)
