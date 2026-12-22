"""UX parity with the prototype (feat/ux-parity): the shell carries the
shared toast and peak-end "done moment", the home makes the space (and
its "Ver raíces" view) discoverable, and the desktop layout stops being
a phone strip floating in a void.

Motion keyframes themselves are pinned in tests/test_motion_css.py.
"""

import re
from pathlib import Path

import pytest

from apps.spaces.example import seed_example
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
APP_CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")
APP_JS = (ROOT / "static/js/app.js").read_text(encoding="utf-8")
SANDBOX_JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
SANDBOX_TPL = (ROOT / "templates/spaces/sandbox.html").read_text(encoding="utf-8")


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("vecina@example.com", onboarding="done")


@pytest.fixture
def logged_client(client, user):
    client.force_login(user)
    return client


class TestShell:
    def test_every_app_page_has_one_shared_toast(self, logged_client, user):
        space = seed_example(user, Space.Kind.GARDEN)
        for path in ("/inicio/", "/jardin/", f"/espacios/{space.pk}/"):
            html = logged_client.get(path).content.decode()
            assert html.count('id="toast"') == 1, path
            assert 'id="toast-act"' in html
            assert "Deshacer" in html

    def test_sandbox_no_longer_ships_its_own_toast(self):
        assert 'id="toast"' not in SANDBOX_TPL

    def test_view_enters_with_a_stagger_flag(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        assert re.search(r'class="view enter[ "]', html)

    def test_toast_and_spark_are_global_helpers(self):
        assert "window.SaphiToast" in APP_JS
        assert "window.SaphiSpark" in APP_JS


class TestDoneMoment:
    def test_inicio_has_the_live_done_pill(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        m = re.search(r'<div class="done-moment[^"]*"[^>]*>', html)
        assert m, "the peak-end pill must be on the home"
        assert 'aria-live="polite"' in m.group(0)
        assert 'pathLength="1"' in html  # the check stroke draws in

    def test_panel_carries_the_pending_count(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        assert re.search(r'id="today-panel"[^>]*data-pending="\d+"', html)

    def test_js_fires_it_when_the_last_task_is_checked(self):
        assert "doneMoment" in APP_JS
        assert "Todo listo por hoy" in APP_JS


class TestHomeSpaceCard:
    def test_card_shows_live_thumbnail_and_roots_entry(self, logged_client, user):
        space = seed_example(user, Space.Kind.GARDEN)
        html = logged_client.get("/inicio/").content.decode()
        assert 'class="home-space' in html
        card = html[html.index('class="home-space') :]
        assert "<svg" in card[:4000], "the live top-down plan thumbnail"
        assert f'href="/espacios/{space.pk}/"' in html
        roots = re.search(
            rf'<a[^>]*href="/espacios/{space.pk}/\?vista=raices"[^>]*>([\s\S]*?)</a>', html
        )
        assert roots and "Ver raíces" in roots.group(1)

    def test_no_card_without_spaces(self, logged_client):
        html = logged_client.get("/inicio/").content.decode()
        assert 'class="home-space' not in html

    def test_card_reuses_the_care_tasks_space_query(self, logged_client, user):
        """The home already loads the user's spaces (+ placements) for the
        care tasks; the card must read that same list, not query again."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        seed_example(user, Space.Kind.GARDEN)
        seed_example(user, Space.Kind.HARVEST)
        logged_client.get("/inicio/")  # first visit records issue sightings
        with CaptureQueriesContext(connection) as ctx:
            logged_client.get("/inicio/")
        space_reads = [
            q["sql"] for q in ctx.captured_queries if q["sql"].startswith('SELECT "spaces_space"')
        ]
        assert len(space_reads) == 1, space_reads

    def test_sandbox_opens_straight_into_roots(self):
        assert 'get("vista")' in SANDBOX_JS
        assert '"raices"' in SANDBOX_JS

    def test_one_time_roots_hint(self):
        assert "saphi-roots-hint" in SANDBOX_JS
        assert "roots-hint" in SANDBOX_JS


class TestLegendPopover:
    def test_referencias_grows_from_its_button(self):
        m = re.search(r"function openDetails\(\) \{([\s\S]*?)\n\}", SANDBOX_JS)
        assert m and 'data-act="ref-pop"' in m.group(1)
        assert "transformOrigin" in SANDBOX_JS


class TestDesktop:
    def test_column_widens_on_desktop(self):
        m = re.search(r"@media \(width >= 900px\) \{([\s\S]*?)\n\}", APP_CSS)
        assert m, "a desktop block must exist"
        assert re.search(r"\.app\s*\{[^}]*max-width:\s*560px", m.group(1))

    def test_sheets_follow_the_column(self):
        sb = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")
        for css in (APP_CSS, sb):
            assert "var(--col-half" in css


class TestTour:
    def test_guide_title_blurs_in_word_by_word(self):
        assert ".guide h1" in APP_JS
        onb = (ROOT / "static/css/onboarding.css").read_text(encoding="utf-8")
        assert "word-in" in onb


class TestFounderMustHaves:
    def test_primary_actions_and_checks_spark(self):
        assert ".btn.primary, .tool.primary" in APP_JS
        assert "if (willBe) spark(check)" in APP_JS

    def test_spark_fires_on_touch_and_sits_on_top(self):
        """Android taps fire pointerdown at once; the burst hangs off
        <body> as position:fixed above every sheet, toast and coach."""
        i = APP_JS.index('addEventListener("pointerdown"')
        assert ".btn.primary, .tool.primary" in APP_JS[i : i + 400]
        assert "document.body.appendChild(s)" in APP_JS
        m = re.search(r"\.spark \{([^}]*)\}", APP_CSS)
        assert m and "position: fixed" in m.group(1)
        z = int(re.search(r"z-index:\s*(\d+)", m.group(1)).group(1))
        assert z > 60, "above the coach mark (60)"

    def test_sandbox_draws_where_the_problem_is(self):
        """Pair issues hatch the footprints' overlap, single-plant issues
        hatch the plant's ring — inside .issue-layer, hidden on drag."""
        i = SANDBOX_JS.index('s += `<g class="issue-layer">`;')
        assert "issueZones(px)" in SANDBOX_JS[i : i + 200]
        assert 'clip-path="url(#izc' in SANDBOX_JS
        css = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")
        assert ".dragging .issue-layer { opacity: 0; }" in css
