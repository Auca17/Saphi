"""Landing v3 (demo-v3 S6-S7): green-forward, the roots carry the story,
a drifting band of real plants and one big install button per device.

S6: "que las raíces tuvieran un poco más de protagonismo relacionado a la
información", "que no fuera tan blanca", "más verdáceo", "un scroll ahí
bonito de plantas", "un botón hermoso al fondo ... o en Android o en PC".
S7: the install is the PWA flow (no .exe / .apk), labelled per platform.
"""

import gzip
import re
from pathlib import Path

import pytest

from apps.waitlist import devices
from apps.waitlist.landing_art import band_plants, caption_tips, segments
from saphi_art.descriptors import SPECIES

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
CSS = (ROOT / "static/css/public.css").read_text(encoding="utf-8")
PUBLIC_JS = (ROOT / "static/js/public.js").read_text(encoding="utf-8")
INSTALL_JS = (ROOT / "static/js/install_prompt.js").read_text(encoding="utf-8")

ANDROID_UA = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
)
IOS_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


def get(client, ua):
    return client.get("/", headers={"User-Agent": ua})


def final_section(html):
    at = html.index('id="descargar"')
    return html[html.rindex("<section", 0, at) : html.index("</section>", at)]


def visible_only(html, platform):
    """The [data-only] pieces CSS shows for this platform."""
    return [
        m.group(2)
        for m in re.finditer(r'data-only="([^"]+)"[^>]*>([\s\S]*?)</', html)
        if platform in m.group(1).split()
    ]


class TestDevices:
    @pytest.mark.parametrize(
        "ua,expected",
        [
            (ANDROID_UA, "android"),
            (IOS_UA, "ios"),
            ("Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X)", "ios"),
            (DESKTOP_UA, "desktop"),
            ("", "desktop"),
            (None, "desktop"),
        ],
    )
    def test_detect(self, ua, expected):
        assert devices.detect(ua) == expected


class TestPlatformCta:
    def test_android_gets_install_on_android(self, client):
        html = get(client, ANDROID_UA).content.decode()
        assert 'class="lv-page" data-platform="android"' in html
        final = final_section(html)
        btn = re.search(
            r'<button[^>]*class="lv-install"[^>]*data-only="android"[\s\S]*?</button>', final
        )
        assert btn and "data-install-app" in btn.group(0)
        assert "Instalar en Android" in btn.group(0)

    def test_desktop_gets_install_on_the_computer(self, client):
        html = get(client, DESKTOP_UA).content.decode()
        assert 'data-platform="desktop"' in html
        final = final_section(html)
        btn = re.search(
            r'<button[^>]*class="lv-install"[^>]*data-only="desktop"[\s\S]*?</button>', final
        )
        assert btn and "data-install-app" in btn.group(0)
        assert "Instalar en la compu" in btn.group(0)

    def test_ios_gets_the_quiet_note_and_the_waitlist(self, client):
        html = get(client, IOS_UA).content.decode()
        assert 'data-platform="ios"' in html
        final = final_section(html)
        assert "iPhone: muy pronto" in final
        assert 'id="signup-box"' in final
        # no install button is shown on iOS: both are scoped to other platforms
        for b in re.findall(r'<button[^>]*class="lv-install"[^>]*>', final):
            assert "ios" not in re.search(r'data-only="([^"]+)"', b).group(1)

    def test_css_shows_only_the_matching_platform(self):
        for p in ("android", "desktop", "ios"):
            assert f'[data-platform="{p}"] [data-only]:not([data-only~="{p}"])' in CSS
        assert re.search(r'\[data-only~="ios"\]\)\s*\{\s*display:\s*none', CSS)

    @pytest.mark.parametrize(
        "ua,label", [(ANDROID_UA, "Instalar en Android"), (DESKTOP_UA, "Instalar en la compu")]
    )
    def test_hero_cta_jumps_to_the_install_section(self, client, ua, label):
        html = get(client, ua).content.decode()
        link = re.search(r'<a class="lv-hero-cta" href="#descargar">([\s\S]*?)</a>', html)
        assert link and label in link.group(1)

    def test_response_varies_on_user_agent(self, client):
        assert "User-Agent" in get(client, ANDROID_UA)["Vary"]

    def test_ipados_correction_in_js(self):
        assert re.search(r"MacIntel[\s\S]{0,60}maxTouchPoints", PUBLIC_JS)
        assert 'dataset.platform = "ios"' in PUBLIC_JS

    def test_no_native_binaries(self, client):
        html = get(client, DESKTOP_UA).content.decode()
        assert ".exe" not in html and ".apk" not in html


class TestInstallSheet:
    def test_sheet_has_two_steps_per_platform(self, client):
        html = get(client, DESKTOP_UA).content.decode()
        m = re.search(r'<div[^>]*id="install-help"[^>]*>', html)
        assert m and "hidden" in m.group(0)
        sheet = html[m.start() : html.index("</div>", m.start())]
        android = re.search(r'<ol data-only="android">([\s\S]*?)</ol>', sheet).group(1)
        desktop = re.search(r'<ol data-only="desktop[^"]*">([\s\S]*?)</ol>', sheet).group(1)
        assert android.count("<li") == 2 and desktop.count("<li") == 2
        assert "menú" in android and "Instalar app" in android
        assert "Chrome o Edge" in desktop and "barra de direcciones" in desktop
        assert re.search(r"<button[^>]*data-install-close", sheet)

    def test_buttons_reuse_the_pwa_prompt(self):
        assert re.search(r"beforeinstallprompt[\s\S]*preventDefault", INSTALL_JS)
        assert "data-install-app" in INSTALL_JS and "install-help" in INSTALL_JS


class TestPlantBand:
    def test_band_lists_real_catalog_plants(self, client):
        html = client.get("/").content.decode()
        band = re.search(r'<ul class="lv-band-track">([\s\S]*?)</ul>', html).group(1)
        names = re.findall(r"<b>([^<]+)</b>", band)
        assert len(names) >= 10
        for name in ("Ceibo", "Flechilla", "Mburucuyá", "Tomate", "Frutilla", "Zapallito"):
            assert name in names
        assert band.count("<svg") >= len(names)  # real art, inline
        assert "Nativa" in band and "Huerta" in band

    def test_band_plants_exist_in_the_art_library(self):
        plants = band_plants()
        assert all(p.key in SPECIES for p in plants)
        assert {p.tag for p in plants} >= {"Nativa", "Huerta"}
        # natives and vegetables interleave
        assert plants[0].tag == "Nativa" and plants[1].tag == "Huerta"

    def test_band_mentions_cuyo(self, client):
        html = client.get("/").content.decode()
        assert "Cuyo" in html and "San Juan" in html

    def test_band_drifts_pauses_and_is_swipeable(self):
        assert re.search(r"@keyframes band-drift\s*\{[^}]*translateX\(-50%\)", CSS)
        assert re.search(r"\.lv-band-view\s*\{[^}]*overflow-x:\s*auto", CSS)
        assert ".lv-band-view:hover .lv-band-track" in CSS
        assert ".lv-band-view:focus-within .lv-band-track" in CSS
        assert "animation-play-state: paused" in CSS
        # the loop is seamless: items are cloned once, hidden from AT
        assert re.search(r"cloneNode\(true\)[\s\S]{0,80}aria-hidden", PUBLIC_JS)

    def test_band_drift_off_under_reduced_motion(self):
        at = CSS.index(".lv-band-view.is-drifting .lv-band-track")
        assert "prefers-reduced-motion: no-preference" in CSS[at - 120 : at]
        assert re.search(
            r"prefers-reduced-motion: reduce[\s\S]*\.lv-band-track[^{]*\{[^}]*animation: none", CSS
        )


class TestRootsCarryTheStory:
    def test_one_mockup_no_grid_of_boxes(self, client):
        html = client.get("/").content.decode()
        assert html.count('class="lv-at lv-mock"') == 1
        assert "lv-mocks" not in html

    def test_turn_messages_hang_off_root_tips(self, client):
        html = client.get("/").content.decode()
        turn = re.search(r'<div class="lv-turn">[\s\S]*?</ul>', html).group(0)
        # heading, mockup and the two benefits are placed at a root tip
        assert turn.count('class="lv-at') == 4
        assert turn.count("--nx:") == 4 and turn.count("--wx:") == 4
        for title in (
            "Tu espacio a escala",
            "Avisos de granizo, Zonda y helada",
            "Qué sembrar cada mes",
        ):
            assert title in turn

    @pytest.mark.parametrize("name", ("narrow", "wide"))
    def test_roots_reach_below_the_knot_to_the_turn(self, name):
        tips = caption_tips(name)
        deepest = max(s.end[1] for s in segments(name))
        assert deepest > max(y for _, y in tips)
        assert len([t for t in tips if t[1] > 600]) >= 4

    def test_messages_appear_as_the_roots_reach_them(self):
        at = CSS.index("@supports (animation-timeline")
        block = CSS[at : at + 1200]
        assert re.search(
            r"\.lv-beat, \.lv-at\s*\{[^}]*animation-timeline: view\(block 0% 22%\)", block
        )
        # the same 78% reading line as the roots
        assert "view-timeline-inset: 0% 22%" in CSS

    def test_reduced_motion_shows_everything(self):
        m = re.findall(r"@media \(prefers-reduced-motion: reduce\)\s*\{([\s\S]*?)\n\}", CSS)
        body = "\n".join(m)
        assert ".lv-at" in body and "stroke-dashoffset: 0" in body and "opacity: 1" in body


class TestGreen:
    def test_deep_green_part_in_both_themes(self):
        deep = re.search(r"\n\.lv-deep\s*\{([^}]*)\}", CSS).group(1)
        assert "--paper: #11271C" in deep and "--ink: #ECF3EE" in deep
        assert re.search(r"body:has\(\.pub-landing\)\s*\{[^}]*background:\s*#0D1F16", CSS)

    def test_lower_part_is_sage_by_day_not_white(self):
        day = re.search(r':root\[data-mode="day"\] \.lv-lower\s*\{([^}]*)\}', CSS).group(1)
        paper = re.search(r"--paper:\s*(#[0-9A-Fa-f]{6})", day).group(1)
        r, g, b = (int(paper[i : i + 2], 16) for i in (1, 3, 5))
        assert g > r and g > b and r < 0xF0  # green-tinted, not white


class TestLight:
    def test_no_external_requests(self, client):
        html = client.get("/").content.decode()
        assert "<img" not in html
        assert not re.search(r'(src|href)="(https?:)?//', html)
        assert "url(http" not in CSS and "@import" not in CSS

    def test_page_js_under_8kb_gzip(self):
        payload = PUBLIC_JS.encode() + INSTALL_JS.encode()
        assert len(gzip.compress(payload, compresslevel=9)) < 8 * 1024
