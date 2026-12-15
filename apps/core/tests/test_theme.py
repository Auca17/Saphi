"""S5: the app opens dark unless the user chose light; the dark theme is
green-tinted glass with a slow dappled light, and light stays a choice
that persists (same "saphi-mode" storage key as before)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TOKENS = (ROOT / "static/css/tokens.css").read_text(encoding="utf-8")
APP_CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")
APP_JS = (ROOT / "static/js/app.js").read_text(encoding="utf-8")

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, django_user_model):
    client.force_login(
        django_user_model.objects.create_user("vecina@example.com", onboarding="done")
    )
    return client


def theme_script(html: str) -> str:
    m = re.search(r"<script[^>]*>\s*/\* Theme before first paint[\s\S]*?</script>", html)
    assert m, "the pre-paint theme script is missing"
    return m.group(0)


class TestDefault:
    def test_app_pages_default_to_dark(self, logged_client):
        js = theme_script(logged_client.get("/inicio/").content.decode())
        assert 'var fallback = "night";' in js
        # a stored choice still wins, then the fallback; no clock rule for the app
        assert js.index('localStorage.getItem("saphi-mode")') < js.index("m = fallback")

    def test_public_pages_keep_their_rule(self, client):
        js = theme_script(client.get("/privacidad/").content.decode())
        assert 'var fallback = "";' in js

    def test_light_is_never_forced_by_the_os(self):
        assert "prefers-color-scheme: light" not in TOKENS


class TestToggle:
    def test_perfil_offers_dark_and_light(self, logged_client):
        html = logged_client.get("/perfil/").content.decode()
        assert 'data-mode-set="night"' in html and 'data-mode-set="day"' in html
        assert "Apariencia" in html

    def test_choice_persists_under_the_existing_key(self):
        assert re.search(r'localStorage\.setItem\("saphi-mode",', APP_JS)


def _hex(name: str, block: str) -> tuple[int, int, int]:
    m = re.search(rf"--{name}:\s*#([0-9A-Fa-f]{{6}})", block)
    assert m, name
    return tuple(int(m.group(1)[i : i + 2], 16) for i in (0, 2, 4))


def _lum(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _block(selector: str) -> str:
    i = TOKENS.index(selector)
    return TOKENS[i : TOKENS.index("}", i)]


class TestLook:
    def test_dark_surfaces_are_green_tinted_not_black(self):
        r, g, b = _hex("paper", _block(':root[data-mode="night"]'))
        assert g > r and g > b and max(r, g, b) >= 0x12

    def test_light_surface_is_less_white(self):
        assert _hex("paper", _block(':root[data-mode="day"]')) != (0xF8, 0xFA, 0xF6)

    @pytest.mark.parametrize("mode", ["night", "day"])
    def test_text_contrast_is_aa(self, mode):
        block = _block(f':root[data-mode="{mode}"]')
        for surface in ("paper", "paper-2"):
            for ink in ("ink", "ink-2", "ink-3"):
                ratio = _contrast(_hex(ink, block), _hex(surface, block))
                assert ratio >= 4.5, (mode, ink, surface, ratio)

    def test_glass_blurs_saturates_and_has_an_edge_highlight(self):
        glass = re.search(r"\n\.glass \{([^}]*)\}", APP_CSS).group(1)
        assert "saturate(" in glass and "blur(" in glass
        assert "var(--glass-edge)" in glass and "var(--glass-hi)" in glass

    def test_dappled_light_moves_and_stops_for_reduced_motion(self):
        assert "@keyframes dapple" in APP_CSS
        reduce = re.findall(r"@media \(prefers-reduced-motion: reduce\) \{([\s\S]*?)\n\}", APP_CSS)
        assert any("body::after" in b for b in reduce)
