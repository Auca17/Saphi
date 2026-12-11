"""Installable surface: manifest richness, themed icons, iOS launch assets."""

import json
import re

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db

ICONS = settings.BASE_DIR / "static" / "icons"


def manifest(client):
    return json.loads(client.get("/manifest.webmanifest").content)


class TestManifest:
    def test_shortcuts_point_at_the_three_tabs(self, client):
        shortcuts = {s["name"]: s for s in manifest(client)["shortcuts"]}
        assert shortcuts["Mi jardín"]["url"] == "/jardin/"
        assert shortcuts["Cosecha"]["url"] == "/cosecha/"
        assert shortcuts["Clima de hoy"]["url"] == "/inicio/"
        # a shortcut without an icon renders as a generic tile
        assert all(s.get("icons") for s in shortcuts.values())

    def test_display_override_falls_back_to_standalone(self, client):
        m = manifest(client)
        assert m["display_override"][0] == "window-controls-overlay"
        assert "standalone" in m["display_override"]
        assert m["display"] == "standalone"

    def test_richer_install_ui_has_screenshots(self, client):
        shots = manifest(client)["screenshots"]
        assert shots
        factors = {s.get("form_factor") for s in shots}
        assert "narrow" in factors and "wide" in factors
        for shot in shots:
            assert (ICONS / shot["src"].rsplit("/", 1)[-1]).exists()
            assert re.fullmatch(r"\d+x\d+", shot["sizes"])

    def test_maskable_and_monochrome_icons(self, client):
        purposes = {
            purpose
            for icon in manifest(client)["icons"]
            for purpose in icon.get("purpose", "").split()
        }
        assert "maskable" in purposes
        assert "monochrome" in purposes  # Android themed icons

    def test_metadata_for_the_store_sheet(self, client):
        m = manifest(client)
        assert m["lang"] == "es-AR"
        assert m["description"]
        assert "lifestyle" in m["categories"]


class TestIconFiles:
    def test_themed_and_apple_icons_exist(self):
        for name in ("icon-monochrome-512.png", "apple-touch-icon-180.png"):
            assert (ICONS / name).exists(), name

    def test_monochrome_icon_is_alpha_only_art(self):
        """Android themed icons tint the alpha channel: the file must be a
        transparent canvas with the mark as the only opaque area."""
        from PIL import Image

        img = Image.open(ICONS / "icon-monochrome-512.png").convert("RGBA")
        w, h = img.size
        edge = img.getpixel((2, 2))
        assert edge[3] == 0, "monochrome icon needs a transparent background"
        mark = img.getpixel((w // 2, int(h * 0.4)))
        assert mark[3] > 200, "the mark itself should be opaque"

    def test_splash_images_cover_common_devices_in_both_schemes(self):
        light = sorted(ICONS.glob("splash-*-light.png"))
        dark = sorted(ICONS.glob("splash-*-dark.png"))
        assert len(light) >= 6
        assert len(dark) == len(light)


class TestHeadSurface:
    def test_theme_color_per_scheme(self, client):
        html = client.get("/").content.decode()
        assert '(prefers-color-scheme: light)" content="#1F4A34"' in html
        assert '(prefers-color-scheme: dark)" content="#0B1310"' in html

    def test_apple_touch_icon_and_splash_links(self, client):
        html = client.get("/").content.decode()
        assert "apple-touch-icon-180.png" in html
        for src in re.findall(r'rel="apple-touch-startup-image" href="([^"]+)"', html):
            assert (ICONS / src.rsplit("/", 1)[-1]).exists(), src


class TestServiceWorker:
    def test_new_icons_are_precached(self, client):
        sw = client.get("/sw.js").content.decode()
        for name in ("apple-touch-icon-180", "icon-monochrome-512", "icon-maskable-512"):
            assert name in sw

    def test_shortcut_targets_are_warmed_skipping_redirects(self, client):
        """Shortcut pages are warmed at install time — but only when the
        response is the real page, never a redirect to /entrar/ (a cached
        login page must never be served as 'inicio')."""
        sw = client.get("/sw.js").content.decode()
        for url in ('"/inicio/"', '"/jardin/"', '"/cosecha/"'):
            assert url in sw
        assert "redirect" in sw
