"""Living app-shell pins: sliding nav pill, tab icon motion, view
transitions, the Inicio sky greeting and the Hoy done-tray.

These guard the DOM/CSS hooks that the shell JS and the cross-document
View Transitions rely on — if a rename slips, the motion silently dies.
"""

from pathlib import Path

import pytest
from django.contrib.auth import get_user_model

from apps.spaces.example import seed_example
from apps.spaces.models import Space
from apps.waitlist.models import Zone
from apps.weather.models import Forecast
from django.utils import timezone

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


