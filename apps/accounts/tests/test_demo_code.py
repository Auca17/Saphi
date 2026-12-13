"""Demo mode: with DEBUG on (no real mail provider), the code page shows the code."""

import pytest
from django.core.cache import cache

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _request_code(client):
    client.post("/entrar/", {"email": "demo@example.com"})
    return client.get("/entrar/codigo/").content.decode()


def test_debug_shows_the_code_on_the_code_page(client, settings):
    settings.DEBUG = True
    html = _request_code(client)
    assert "data-demo-code" in html
    code = client.session.get("accounts_demo_code")
    assert code and code in html


def test_production_never_shows_the_code(client, settings):
    settings.DEBUG = False
    html = _request_code(client)
    assert "data-demo-code" not in html
    assert "accounts_demo_code" not in client.session
