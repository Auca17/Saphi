"""WhatsApp preview of a shared space: its postal is the preview image."""

import re
from html import unescape

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def meta(html: str, attr: str, key: str) -> str:
    match = re.search(rf'<meta {attr}="{re.escape(key)}" content="([^"]*)"', html)
    assert match, f"missing <meta {attr}={key!r}>"
    return unescape(match.group(1))


def test_shared_space_previews_its_postal(client, share_link):
    url = reverse("share-public", args=[share_link.token])
    html = client.get(url).content.decode()
    postal = reverse("share-postal-png", args=[share_link.token])
    assert meta(html, "property", "og:image") == f"http://testserver{postal}"
    assert meta(html, "property", "og:title") == "Mi patio · Saphi"
    assert meta(html, "property", "og:description") == meta(html, "name", "description")
    assert meta(html, "property", "og:url") == f"http://testserver{url}"
    assert meta(html, "name", "twitter:card") == "summary_large_image"


def test_shared_space_stays_out_of_search(client, share_link):
    res = client.get(reverse("share-public", args=[share_link.token]))
    assert '<meta name="robots" content="noindex">' in res.content.decode()
    assert "noindex" in res["X-Robots-Tag"]
