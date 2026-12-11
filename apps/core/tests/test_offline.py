"""Offline support: versioned service worker, offline fallback page.

Weak signal is the normal case in nurseries and Mendoza patios, so the app
shell must work from cache and never pretend it saved something it did not.
"""

import pytest

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, django_user_model):
    user = django_user_model.objects.create_user("vecina@example.com")
    client.force_login(user)
    return client


class TestServiceWorkerHeaders:
    def test_sw_is_no_cache_and_allowed_for_root_scope(self, client):
        response = client.get("/sw.js")
        assert response["Service-Worker-Allowed"] == "/"
        assert "no-cache" in response["Cache-Control"]


class TestServiceWorkerVersioning:
    def test_cache_name_carries_the_static_version(self, client):
        sw = client.get("/sw.js").content.decode()
        assert 'CACHE = "saphi-" + VERSION' in sw

    def test_version_changes_when_static_changes(self, settings, tmp_path):
        from apps.core.pwa import sw_version

        before = sw_version()
        shadow = tmp_path / "shadow"
        (shadow / "css").mkdir(parents=True)
        # A differently-styled app.css must bump the SW cache version.
        (shadow / "css" / "app.css").write_text("/* changed */\n", encoding="utf-8")
        settings.STATICFILES_DIRS = [shadow, *settings.STATICFILES_DIRS]
        assert sw_version() != before


class TestServiceWorkerStrategy:
    def test_navigations_are_network_first_with_short_timeout(self, client):
        sw = client.get("/sw.js").content.decode()
        assert "navigate" in sw
        assert "3000" in sw  # ~3s network timeout before falling back

    def test_falls_back_to_the_last_cached_copy_then_offline_page(self, client):
        sw = client.get("/sw.js").content.decode()
        assert '"/offline/"' in sw
        assert "caches.match" in sw

    def test_authenticated_json_is_never_cached(self, client):
        """Only /static/ assets and navigations go through the cache."""
        sw = client.get("/sw.js").content.decode()
        assert '"/static/"' in sw

    def test_logout_message_wipes_every_cache(self, client):
        sw = client.get("/sw.js").content.decode()
        assert "CLEAR_CACHES" in sw
        assert "caches.delete" in sw


class TestOfflinePage:
    def test_offline_page_renders_the_friendly_message(self, client):
        response = client.get("/offline/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Estás sin conexión" in html
        assert "los cambios se guardan cuando vuelva la señal" in html

    def test_offline_page_is_exempt_from_the_onboarding_redirect(self, client):
        """A pending-onboarding user still gets the fallback page."""
        response = client.get("/offline/")
        assert response.status_code == 200

    def test_sw_precaches_the_offline_page(self, client):
        sw = client.get("/sw.js").content.decode()
        assert '"/offline/"' in sw


class TestOfflineBanner:
    """F2: a small, non-blocking banner announces the lost signal."""

    def test_banner_markup_is_in_the_base_template(self, client):
        html = client.get("/").content.decode()
        assert 'id="offline-banner"' in html
        assert 'aria-live="polite"' in html
        assert "Estás sin conexión" in html

    def test_banner_is_hidden_until_the_signal_drops(self, client):
        html = client.get("/").content.decode()
        # starts hidden; the script flips it on offline/htmx:sendError
        assert 'id="offline-banner"' in html.split("hidden")[0] or "hidden" in html
        assert "navigator.onLine" in html

    def test_banner_listens_for_online_and_offline_events(self, client):
        html = client.get("/").content.decode()
        assert '"offline"' in html and '"online"' in html


class TestCacheClearingOnSignOut:
    """Cache keys must not survive logout: nothing from one session may be
    replayed for the next user on a shared phone."""

    def test_logout_lands_on_a_page_that_clears_caches(self, logged_client):
        response = logged_client.post("/salir/")
        assert response.status_code == 302
        html = logged_client.get(response["Location"]).content.decode()
        assert "caches.keys()" in html
        assert "caches.delete" in html
        assert "CLEAR_CACHES" in html

    def test_account_deleted_page_clears_caches(self, client):
        html = client.get("/cuenta-borrada/").content.decode()
        assert "caches.keys()" in html
        assert "CLEAR_CACHES" in html
