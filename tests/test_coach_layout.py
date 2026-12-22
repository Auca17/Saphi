"""Sandbox coach mark stays put while the page enters (S6, CLS).

`.view` runs its entrance `rise` with a transform, and a transformed
ancestor becomes the containing block of position:fixed children. A coach
inside `.view` was painted at the top of the short view and then jumped to
the bottom of the screen when the animation ended (CLS 0.27-0.33 on a
throttled phone). Rendered outside `.view`, it is placed once.
"""

import pytest
from django.contrib.auth import get_user_model

from apps.spaces.example import seed_example
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db


def test_coach_renders_outside_the_animated_view(client):
    user = get_user_model().objects.create_user(
        email="c@example.com", onboarding="done", coach_mark=True
    )
    space = seed_example(user, Space.Kind.GARDEN)
    client.force_login(user)
    html = client.get(f"/espacios/{space.pk}/").content.decode()
    assert 'id="coach"' in html
    assert html.index('id="coach"') > html.index("</main>")
    # its dismiss script still follows the markup it binds to
    assert html.index('id="coach"') < html.index('"/guia/vista/"')


def test_toolbar_waits_for_the_drawn_plan():
    """The stage is drawn by the deferred sandbox module; with the lighter
    page the first paint can land before it, and the toolbar under the
    empty stage then jumped ~500 px down (Lighthouse CLS 0.20). It stays
    hidden (still laid out) until the plan exists."""
    from pathlib import Path

    from django.conf import settings

    css = (Path(settings.BASE_DIR) / "static" / "css" / "app.css").read_text(encoding="utf-8")
    assert ".stage:empty + .tools { visibility: hidden; }" in css


def _css(name):
    from pathlib import Path

    from django.conf import settings

    return (Path(settings.BASE_DIR) / "static/css" / name).read_text(encoding="utf-8")


def test_an_open_sheet_hides_the_tab_bar():
    """The bar painted over the sheet and covered "Listo" and the bin."""
    assert ".app:has(.sheet.open) .nav {" in _css("app.css")


def test_the_view_tilt_cannot_widen_the_page():
    """Plan -> roots swings past the screen edge; phones grew the page to
    fit and the roots chart redrew itself twice as wide."""
    assert ".sbx { overflow-x: clip; }" in _css("sandbox.css")
