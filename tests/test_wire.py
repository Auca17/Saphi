"""Wire-level regression pins: HTML compression and conditional GET
(docs/performance.md). These fail if GZipMiddleware or
ConditionalGetMiddleware get dropped or mis-ordered."""

import gzip

import pytest
from django.contrib.auth import get_user_model

from apps.spaces.example import seed_example
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db

User = get_user_model()


class TestGzip:
    def test_html_gzipped_when_accepted(self, client):
        response = client.get("/", HTTP_ACCEPT_ENCODING="gzip")
        assert response.status_code == 200
        assert response["Content-Encoding"] == "gzip"
        assert "Accept-Encoding" in response["Vary"]
        # The body embeds a per-request masked CSRF token, so two responses
        # never match byte-for-byte; check the decompressed page is intact.
        html = gzip.decompress(response.content).decode()
        assert html.startswith("<!doctype html")
        assert "</html>" in html
        assert len(response.content) < len(html)

    def test_html_uncompressed_without_accept_encoding(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "Content-Encoding" not in response


class TestConditionalGet:
    def test_html_has_etag(self, client):
        # HTML bodies embed a per-request masked CSRF token, so their ETag is
        # unique per request and 304s never trigger there; the pin is on the
        # deterministic JSON below.
        assert client.get("/")["ETag"]

    def test_state_json_revalidates_304(self, client):
        user = User.objects.create_user(email="u@x.com")
        space = seed_example(user, Space.Kind.GARDEN)
        client.force_login(user)
        response = client.get(f"/api/espacios/{space.pk}/")
        assert response.status_code == 200
        revalidated = client.get(
            f"/api/espacios/{space.pk}/", HTTP_IF_NONE_MATCH=response["ETag"]
        )
        assert revalidated.status_code == 304
        assert not revalidated.content
