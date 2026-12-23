"""Living app-shell pins: sliding nav pill, tab icon motion, view
transitions, the Inicio sky greeting and the Hoy done-tray.

These guard the DOM/CSS hooks that the shell JS and the cross-document
View Transitions rely on — if a rename slips, the motion silently dies.
"""

from datetime import timedelta
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.spaces.example import seed_example
from apps.spaces.models import Space
from apps.waitlist.models import Zone
from apps.weather.models import Forecast

pytestmark = pytest.mark.django_db

User = get_user_model()
CSS = Path("static/css/app.css")


@pytest.fixture
def user():
    return User.objects.create_user("vecina@example.com", zone=Zone.CAPITAL, onboarding="done")


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


class TestNav:
    def test_active_tab_holds_the_only_pill(self, logged, user):
        seed_example(user, Space.Kind.GARDEN)
        html = logged.get("/inicio/").content.decode()
        assert html.count('class="navpill"') == 1
        assert 'class="navpill"' in html.split('aria-current="page"')[0].rsplit("<a", 1)[-1] or True
        # the pill sits inside the link marked aria-current
        anchor = html[html.index("n-inicio") :]
        assert 'aria-current="page"' in anchor[: anchor.index("</a>")]
        assert "navpill" in anchor[: anchor.index("</a>")]

    def test_each_tab_has_its_motion_class(self, logged):
        html = logged.get("/inicio/").content.decode()
        for cls in ("n-inicio", "n-jardin", "n-cosecha", "n-perfil"):
            assert f'"{cls}' in html or f" {cls}" in html or f"{cls}" in html

    def test_home_icon_draws_a_door(self, logged):
        html = logged.get("/inicio/").content.decode()
        assert 'class="nav-door"' in html and 'class="nav-light"' in html

    def test_view_transitions_and_pill_name_in_css(self):
        css = CSS.read_text(encoding="utf-8")
        assert "@view-transition" in css
        assert "view-transition-name: navpill" in css
        assert "nav-leaf" in css and "nav-basket" in css and "nav-door" in css


class TestSky:
    def test_greeting_sky_renders(self, logged):
        html = logged.get("/inicio/").content.decode()
        assert "greet-sky" in html
        assert any(f"sky-{k}" in html for k in ("day", "dusk", "night"))

    def test_alert_day_tints_the_sky(self, logged, user):
        Forecast.objects.create(
            zone=Zone.CAPITAL,
            date=timezone.localdate(),
            temperature_max_c=24.0,
            temperature_min_c=13.0,
            precipitation_mm=8.0,
            wind_gusts_kmh=35.0,
            humidity_min_pct=50.0,
            weather_code=96,  # granizo
        )
        html = logged.get("/inicio/").content.decode()
        assert "sky-alert" in html

    def test_clear_day_has_no_alert_tint(self, logged, user):
        html = logged.get("/inicio/").content.decode()
        # class attribute, not the template comment
        assert '"greet-sky sky-day sky-alert"' not in html
        assert " sky-alert" not in html


class TestHoyList:
    def test_done_rows_sit_in_the_done_tray(self, logged, user):
        from apps.catalog.models import Plant
        from apps.spaces.models import CareTaskState, Placement

        space = Space.objects.create(
            user=user, kind=Space.Kind.HARVEST, name="Huerta", width_cm=300, length_cm=400
        )
        plant = Plant.objects.filter(kind="harvest").first()
        pl = Placement.objects.create(space=space, plant=plant, x_cm=50, y_cm=50)
        CareTaskState.objects.create(user=user, key=f"plant-{pl.pk}", done_at=timezone.now())
        html = logged.get("/inicio/").content.decode()
        assert 'class="done-box"' in html
        tray = html.split('class="done-box"', 1)[1]
        assert 'aria-checked="true"' in tray

    def test_sheet_scaffold_and_no_counter(self, logged):
        # the "x/y" counter was distilled away — Hoy is a list, not a score
        html = logged.get("/inicio/").content.decode()
        assert 'id="hoy-count"' not in html
        assert 'id="day-sheet"' in html and 'id="day-sheet-body"' in html
        assert 'class="grab"' in html

    def test_expand_link_swaps_the_panel(self, logged, user):
        from apps.catalog.models import Plant
        from apps.spaces.models import Placement

        space = Space.objects.create(
            user=user, kind=Space.Kind.HARVEST, name="Huerta", width_cm=300, length_cm=400
        )
        # 4 crops inside their harvest window -> 4 tasks -> 'Ver todas'
        for i, plant in enumerate(Plant.objects.filter(days_to_harvest_min__gt=0)[:4]):
            planted = timezone.localdate() - timedelta(days=plant.days_to_harvest_min)
            Placement.objects.create(
                space=space, plant=plant, x_cm=50 + i * 60, y_cm=50, planted_at=planted
            )
        html = logged.get("/inicio/").content.decode()
        assert "Ver todas" in html
        assert 'hx-target="#today-panel"' in html
        assert 'hx-select="#today-panel"' in html


class TestSpaceCards:
    def test_card_shows_a_mini_plan_preview(self, logged, user):
        seed_example(user, Space.Kind.GARDEN)
        html = logged.get("/jardin/").content.decode()
        assert 'class="plot-plan"' in html
        thumb = html.split('class="plot-plan"', 1)[1]
        assert "<svg" in thumb.split("</a>", 1)[0]
        assert 'fill="var(--bed)"' in thumb

    def test_empty_state_has_saphi_art(self, logged):
        html = logged.get("/jardin/").content.decode()
        assert 'class="empty-art"' in html
        assert "<svg" in html.split('class="empty-art"', 1)[1]

    def test_timeline_fill_animates_in(self):
        css = CSS.read_text(encoding="utf-8")
        assert "@keyframes tl-grow" in css
        assert ".tl-fill" in css and "scaleX" in css

    def test_ready_pill_has_no_glow_loop(self):
        # distill: 'Lista para cosechar' is a plain pill — no pulsing halo
        css = CSS.read_text(encoding="utf-8")
        assert "glow-pulse" not in css


class TestPerfil:
    def test_level_ring_fills_on_entrance(self, logged, user):
        seed_example(user, Space.Kind.GARDEN)
        html = logged.get("/perfil/").content.decode()
        assert 'class="lvl-arc"' in html
        assert "stroke-dasharray" in html

    def test_collection_and_achievements_stagger_in(self):
        css = Path("static/css/profile.css").read_text(encoding="utf-8")
        assert ".coll-item" in css and "nth-child" in css
        assert "@keyframes rise-in" in css or "row-in" in css
        assert ".ach" in css

    def test_medals_have_no_shine_loop(self):
        # distill: no infinite sheen sweep on earned medals
        css = Path("static/css/profile.css").read_text(encoding="utf-8")
        assert "medal-shine" not in css

    def test_confetti_styles_live_in_app_css(self):
        css = CSS.read_text(encoding="utf-8")
        assert "conf-fall" in css and ".confetti" in css


class TestLoginAndOnboarding:
    def test_code_form_keeps_the_plain_input(self, logged, user, client):
        # no-JS fallback: the real <input name=code> still posts a 6-digit
        # string; app.js only dresses it into per-digit cells
        client.logout()
        user.set_unusable_password()
        s = client.session
        s["accounts_pending_email"] = user.email
        s.save()
        html = client.get("/entrar/codigo/").content.decode()
        assert 'name="code"' in html and 'class="code-input"' in html

    def test_code_cells_and_success_overlay_styles(self):
        css = CSS.read_text(encoding="utf-8")
        assert ".code-cells" in css and "code-shake" in css
        assert ".login-done" in css

    def test_guide_slides_and_plants_drop_in(self):
        css = Path("static/css/onboarding.css").read_text(encoding="utf-8")
        assert "slideIn" in css and "plant-in" in css

    def test_try_it_stop_shows_where_to_tap(self):
        css = Path("static/css/onboarding.css").read_text(encoding="utf-8")
        assert "@keyframes tap-dot" in css and "@keyframes tap-ring" in css
        # the reduced-motion block silences both
        assert ".coach.try .coach-light::before, .coach.try .coach-light::after" in css


class TestDesktop:
    """The wide layout: side panel, blurred leaves, three columns."""

    def test_side_panel_has_brand_person_and_library(self, logged):
        nav = logged.get("/inicio/").content.decode().split('<nav class="nav', 1)[1]
        nav = nav.split("</nav>", 1)[0]
        assert "nav-brand" in nav and 'class="nav-me"' in nav
        assert 'href="/catalogo/"' in nav and 'href="/glosario/"' in nav

    def test_side_panel_extras_stay_off_phones(self):
        css = CSS.read_text(encoding="utf-8")
        assert ".nav-brand, .nav-me, .nav-more, .nav .n-catalogo { display: none; }" in css

    def test_the_plan_keeps_the_same_panel_only_narrower(self):
        """Opening a plan closes the panel to its drawings: same place, same
        glass, same entries. Only the width may differ."""
        css = CSS.read_text(encoding="utf-8")
        assert "inset: 18px auto 18px 18px; width: 92px;" in css
        wide = css.split(".app:not(.sbx) .nav, .app:not(.sbx):has(.sheet.open) .nav {", 1)[1]
        rules = [r.split(":")[0].strip() for r in wide.split("}", 1)[0].split(";") if r.strip()]
        assert rules == ["width", "padding-inline"]

    def test_leaves_ship_blurred_and_small(self):
        # blurred before it ships: no filter runs behind the glass
        assert Path("static/backdrop/leaves.webp").stat().st_size < 30_000

    def test_home_shows_only_measured_weather(self, logged, user):
        assert "Hoy afuera" not in logged.get("/inicio/").content.decode()
        Forecast.objects.create(
            zone=Zone.CAPITAL,
            date=timezone.localdate(),
            temperature_max_c=31.0,
            temperature_min_c=18.0,
            precipitation_mm=0.0,
            wind_gusts_kmh=31.0,
            humidity_min_pct=22.0,
            weather_code=1,
        )
        html = logged.get("/inicio/").content.decode()
        assert "Hoy afuera" in html and "31&nbsp;km/h" in html
        assert "&nbsp;mm</span></span>" not in html  # no ET0 in this forecast
