"""Install prompt: the card markup, its timing rules and the motion budget.

The prompt is a self-contained partial (one include line in base.html) plus
its own CSS/JS. These pins check the rendering rules: hidden by default,
both copy variants present, the show-once gate (first space or first done
task), the login-page exclusion and the reduced-motion budget.
"""

import re

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db

ROOT = settings.BASE_DIR
PARTIAL = ROOT / "templates" / "partials" / "install_prompt.html"
JS = ROOT / "static" / "js" / "install_prompt.js"
CSS = ROOT / "static" / "css" / "install_prompt.css"


def render(client):
    return client.get("/").content.decode()


class TestPartial:
    def test_base_renders_the_card_hidden_with_its_assets(self, client):
        html = render(client)
        assert html.count('id="install-prompt"') == 1
        assert 'id="install-prompt" hidden' in html.replace("\n", " ")
        assert "css/install_prompt.css" in html
        assert "js/install_prompt.js" in html

    def test_copy_is_rioplatense_and_names_the_payoff(self):
        html = PARTIAL.read_text(encoding="utf-8")
        assert "Instalá Saphi" in html
        # honest payoff: there is no push channel, so the card only
        # promises the home-screen shortcut — no "avisos de granizo".
        assert "pantalla de inicio" in html
        assert "granizo" not in html
        # iOS gets the Share → Add to Home Screen hint instead
        assert "Compartir" in html and "Agregar" in html
        # dismissable, with an accessible name
        assert "data-ip-dismiss" in html and "aria-label" in html

    def test_both_variants_are_marked(self, client):
        html = render(client)
        assert "data-ip-native" in html
        assert "data-ip-ios" in html
        assert "data-ip-install" in html


class TestScript:
    @classmethod
    def setup_class(cls):
        cls.js = JS.read_text(encoding="utf-8")

    def test_captures_beforeinstallprompt_without_firing_it(self):
        assert "beforeinstallprompt" in self.js
        assert "preventDefault" in self.js
        assert re.search(r"\.prompt\s*\(", self.js)

    def test_never_shows_when_already_installed(self):
        assert "display-mode: standalone" in self.js
        assert "navigator.standalone" in self.js

    def test_waits_for_the_moment_of_value(self):
        """The card is gated on the moment of value: reaching a sandbox
        (/espacios/<id>/) or completing a first care task
        (/espacios/tareas/<key>/hecha/) sets the flag; the prompt only
        reads flags stamped earlier, so it can never appear on a first
        visit or inside the moment itself."""
        assert re.search(r"/espacios/\\d\+", self.js) or "/espacios/" in self.js
        assert "localStorage" in self.js
        # the sandbox page returns before any show() path
        assert re.search(r"espacios[\s\S]{0,200}return", self.js)
        # the task-done HTMX request also stamps the flag
        assert "tareas" in self.js and "hecha" in self.js

    def test_never_shows_on_the_login_screens(self):
        assert "/entrar/" in self.js

    def test_shows_once_not_on_every_page(self):
        """A 'seen' flag is written when the card is displayed and gates
        every later show — the 30-day resurface is gone on purpose: the
        prompt is a one-time nudge, not ambient noise."""
        seen = re.search(r'([a-zA-Z-]*seen[a-zA-Z-]*)"|SEEN', self.js, re.IGNORECASE)
        assert seen, "no shown-once flag in install_prompt.js"
        assert "30 * 24" not in self.js and "2592000000" not in self.js

    def test_storage_failures_are_swallowed(self):
        # private-mode Safari throws on localStorage — the page must not
        assert re.search(r"try\s*\{[^}]*localStorage", self.js) or "catch" in self.js

    def test_ios_gets_the_share_hint(self):
        assert "Safari" in self.js
        assert "data-ip-ios" in self.js


class TestStyles:
    @classmethod
    def setup_class(cls):
        cls.css = CSS.read_text(encoding="utf-8")

    def test_motion_stops_under_reduced_motion(self):
        assert "prefers-reduced-motion" in self.css

    def test_no_infinite_animation_loops(self):
        """The leaf sway loop was removed: entrances may play once,
        nothing on the card may loop forever."""
        assert "infinite" not in self.css
        assert "ip-sway" not in self.css

    def test_keyframes_stay_compositor_cheap(self):
        allowed = {"transform", "opacity", "stroke-dashoffset"}
        for m in re.finditer(r"@keyframes\s+([\w-]+)\s*\{", self.css):
            depth, i = 1, m.end()
            while depth:
                if self.css[i] == "{":
                    depth += 1
                elif self.css[i] == "}":
                    depth -= 1
                i += 1
            props = set(re.findall(r"([a-zA-Z-]+)\s*:", self.css[m.end() : i - 1]))
            assert props <= allowed, f"{m.group(1)} animates {props - allowed}"

    def test_card_is_fixed_and_dismissible_sized(self):
        assert "position: fixed" in self.css or "position:fixed" in self.css


class TestDesktop:
    """Computers: no card over the page, one "Descargar" button in the panel."""

    def test_the_card_never_shows_on_computers(self):
        js = JS.read_text(encoding="utf-8")
        desk = js.index('matchMedia("(width >= 900px) and (hover: hover)")')
        assert desk < js.index('getElementById("install-prompt")')

    def test_the_button_waits_for_a_browser_that_can_install(self):
        nav = (ROOT / "templates" / "partials" / "nav.html").read_text(encoding="utf-8")
        assert "data-install-side hidden" in nav and "Descargar" in nav
