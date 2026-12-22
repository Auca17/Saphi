"""Search and link-preview surface: sitemap.xml, robots.txt and the
Open Graph / Twitter tags WhatsApp and search engines read."""

import re
from html import unescape

import pytest

from apps.catalog.models import GlossaryTerm, Plant

pytestmark = pytest.mark.django_db


def meta(html: str, attr: str, key: str) -> str:
    """Content of <meta {attr}="{key}" content="...">; fails when absent."""
    match = re.search(rf'<meta {attr}="{re.escape(key)}" content="([^"]*)"', html)
    assert match, f"missing <meta {attr}={key!r}>"
    return unescape(match.group(1))


class TestSitemap:
    def test_lists_public_pages_plants_and_terms(self, client):
        res = client.get("/sitemap.xml")
        assert res.status_code == 200
        assert res["Content-Type"].startswith("application/xml")
        body = res.content.decode()
        plant = Plant.objects.order_by("pk").first()
        term = GlossaryTerm.objects.order_by("pk").first()
        for path in ("/", "/catalogo/", "/glosario/", "/privacidad/"):
            assert f"<loc>http://testserver{path}</loc>" in body
        assert f"<loc>http://testserver/catalogo/{plant.slug}/</loc>" in body
        assert f"<loc>http://testserver/glosario/{term.slug}/</loc>" in body
        assert body.count("/catalogo/") == Plant.objects.count() + 1
        assert body.count("/glosario/") == GlossaryTerm.objects.count() + 1

    def test_leaves_out_private_pages(self, client):
        body = client.get("/sitemap.xml").content.decode()
        for path in ("/inicio/", "/perfil/", "/entrar/", "/p/", "/api/", "/admin/"):
            assert f"testserver{path}" not in body


class TestRobots:
    def test_points_to_the_sitemap_and_blocks_private_areas(self, client):
        res = client.get("/robots.txt")
        assert res.status_code == 200
        assert res["Content-Type"].startswith("text/plain")
        lines = res.content.decode().splitlines()
        assert "User-agent: *" in lines
        assert "Sitemap: http://testserver/sitemap.xml" in lines
        for path in ("/admin/", "/api/", "/entrar/", "/perfil/", "/p/", "/inicio/", "/espacios/"):
            assert f"Disallow: {path}" in lines

    def test_keeps_the_catalog_crawlable(self, client):
        lines = client.get("/robots.txt").content.decode().splitlines()
        assert not any(line.startswith("Disallow: /catalogo") for line in lines)
        assert not any(line.startswith("Disallow: /glosario") for line in lines)
        assert "Disallow: /" not in lines


class TestLinkPreview:
    def test_landing_has_a_full_preview_card(self, client):
        html = client.get("/").content.decode()
        assert meta(html, "property", "og:site_name") == "Saphi"
        assert meta(html, "property", "og:type") == "website"
        assert meta(html, "property", "og:locale") == "es_AR"
        assert meta(html, "property", "og:url") == "http://testserver/"
        assert meta(html, "property", "og:title")
        assert meta(html, "property", "og:description") == meta(html, "name", "description")
        image = meta(html, "property", "og:image")
        assert re.fullmatch(r"http://testserver/static/icons/share-card[^\"]*\.png", image)
        assert meta(html, "property", "og:image:width") == "1200"
        assert meta(html, "property", "og:image:height") == "630"
        assert meta(html, "property", "og:image:alt")
        assert meta(html, "name", "twitter:card") == "summary_large_image"
        assert '<link rel="canonical" href="http://testserver/">' in html

    def test_share_card_image_is_served(self, client):
        html = client.get("/").content.decode()
        path = meta(html, "property", "og:image").removeprefix("http://testserver")
        from django.contrib.staticfiles import finders

        found = finders.find(path.removeprefix("/static/"))
        assert found, path
        from PIL import Image

        with Image.open(found) as img:
            assert img.size == (1200, 630)

    def test_canonical_drops_the_query_string(self, client):
        html = client.get("/catalogo/?q=lavanda").content.decode()
        assert '<link rel="canonical" href="http://testserver/catalogo/">' in html
        assert meta(html, "property", "og:url") == "http://testserver/catalogo/"

    def test_nursery_qr_landing_is_canonical_to_the_plain_landing(self, client):
        from apps.waitlist.models import Nursery

        Nursery.objects.create(name="Vivero Los Álamos", slug="alamos", zone="maipu")
        html = client.get("/v/alamos/").content.decode()
        assert '<link rel="canonical" href="http://testserver/">' in html
        assert meta(html, "property", "og:url") == "http://testserver/"

    def test_plant_sheet_previews_the_plant(self, client):
        plant = Plant.objects.order_by("pk").first()
        html = client.get(f"/catalogo/{plant.slug}/").content.decode()
        assert plant.name in meta(html, "property", "og:title")
        description = meta(html, "name", "description")
        assert plant.name in description
        assert meta(html, "property", "og:description") == description
        assert meta(html, "property", "og:url") == f"http://testserver/catalogo/{plant.slug}/"

    def test_glossary_term_previews_its_definition(self, client):
        term = GlossaryTerm.objects.order_by("pk").first()
        html = client.get(f"/glosario/{term.slug}/").content.decode()
        assert term.term in meta(html, "property", "og:title")
        assert meta(html, "name", "description") == term.short_definition
        assert meta(html, "property", "og:description") == term.short_definition

    def test_landing_describes_the_app_for_search_engines(self, client):
        html = client.get("/").content.decode()
        match = re.search(
            r'<script type="application/ld\+json" nonce="([^"]+)">(.*?)</script>', html, re.S
        )
        assert match
        import json

        data = json.loads(match.group(2))
        assert data["@type"] == "WebApplication"
        assert data["name"] == "Saphi"
        assert data["url"] == "http://testserver/"
        assert data["inLanguage"] == "es-AR"
