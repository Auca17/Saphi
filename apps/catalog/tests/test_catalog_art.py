"""Catalog art is readable on a phone: 80 px cropped thumbs, a big hero.

Founder: "no puedo ver bien la app" — the list drew each plant at 52 px
inside a 120x150 cell, so small herbs were specks.
"""

import re

import pytest

pytestmark = pytest.mark.django_db


def _svgs(html, cls):
    return re.findall(rf'<span class="{cls}"[^>]*>\s*(<svg[^>]*>)', html)


class TestCatalogList:
    def test_thumbs_are_cropped_squares_of_at_least_72px(self, client):
        html = client.get("/catalogo/").content.decode()
        tags = _svgs(html, "cat-art")
        assert len(tags) == 132
        for tag in tags:
            w = int(re.search(r'width="(\d+)"', tag).group(1))
            h = int(re.search(r'height="(\d+)"', tag).group(1))
            assert w >= 72 and w == h, tag
            assert 'viewBox="0 0 120 150"' not in tag  # cropped to the plant

    def test_htmx_partial_uses_the_same_thumbs(self, client):
        html = client.get("/catalogo/", {"q": "tomate"}, HTTP_HX_REQUEST="true").content.decode()
        tags = _svgs(html, "cat-art")
        assert tags and all('width="120"' in t for t in tags)

    def test_catalog_css_loads_on_catalog_pages_only(self, client):
        assert "css/catalog.css" in client.get("/catalogo/").content.decode()
        assert "css/catalog.css" in client.get("/catalogo/tomate/").content.decode()
        assert "css/catalog.css" not in client.get("/").content.decode()


class TestPlantSheet:
    def test_hero_is_a_big_cropped_drawing(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        tag = re.search(r'<div class="sh-hero"[^>]*>\s*(<svg[^>]*>)', html).group(1)
        assert int(re.search(r'width="(\d+)"', tag).group(1)) >= 200


class TestRecognizableStage:
    def test_harvest_plants_show_their_harvest_and_garden_plants_their_bloom(self, client):
        """A beginner knows a lettuce by its head, not its bolting stalk."""
        html = client.get("/catalogo/").content.decode()
        assert 'aria-label="Lechuga — Cosecha"' in html
        assert 'aria-label="Tomate — Cosecha"' in html
        assert 'aria-label="Lavanda — Flor"' in html
