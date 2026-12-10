"""Public read-only catalog: /catalogo/ with HTMX search and plant sheets."""

import pytest

from apps.catalog.models import GlossaryTerm, Plant

pytestmark = pytest.mark.django_db


def plant(sci):
    return Plant.objects.get(scientific_name=sci)


class TestCatalogIndex:
    def test_lists_all_species(self, client):
        response = client.get("/catalogo/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Lavanda" in html
        assert "Zanahoria" in html
        assert "Catálogo" in html

    def test_search_filters_by_common_and_scientific_name(self, client):
        html = client.get("/catalogo/", {"q": "tomate"}).content.decode()
        assert "Tomate" in html
        assert "Lavanda" not in html
        html = client.get("/catalogo/", {"q": "lavandula"}).content.decode()
        assert "Lavanda" in html
        assert "Tomate" not in html

    def test_kind_filter(self, client):
        html = client.get("/catalogo/", {"kind": "harvest"}).content.decode()
        assert "Tomate" in html
        assert "Lavanda" not in html

    def test_htmx_search_returns_only_the_list(self, client):
        response = client.get("/catalogo/", {"q": "ment"}, headers={"HX-Request": "true"})
        html = response.content.decode()
        assert "Menta" in html
        assert "<html" not in html  # partial, not a full page

    def test_empty_result_message(self, client):
        html = client.get("/catalogo/", {"q": "zzzqqq"}).content.decode()
        assert "Ninguna planta coincide" in html


class TestPlantDetail:
    def test_detail_page_by_slug(self, client):
        response = client.get("/catalogo/lavanda/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Lavanda" in html
        assert "Lavandula angustifolia" in html
        assert "Sol pleno" in html
        assert "Agua 2/10" in html
        assert "Nativa" not in html

    def test_shows_pair_relations_with_reason_and_confidence(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        assert "Albahaca" in html
        assert "compañera tradicional" in html
        assert "Tradicional" in html
        assert "Maíz" in html  # the bad pair

    def test_shows_root_system(self, client):
        html = client.get("/catalogo/zanahoria/").content.decode()
        assert "Raíz pivotante" in html

    def test_flags_are_labeled(self, client):
        html = client.get("/catalogo/acacia-negra/").content.decode()
        assert "Invasora en Argentina" in html
        html = client.get("/catalogo/ceibo/").content.decode()
        assert "Nativa" in html

    def test_unknown_slug_is_404(self, client):
        assert client.get("/catalogo/nada/").status_code == 404

    def test_sowing_months_shown_for_crops(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        assert "ago" in html.lower() or "agosto" in html.lower()


class TestGlossaryAutoLink:
    def test_first_occurrence_of_a_term_is_linked(self, client):
        GlossaryTerm.objects.create(
            term="Perenne",
            slug="perenne",
            short_definition="Planta que vive varios años.",
            explanation="...",
            category="plantas",
        )
        html = client.get("/catalogo/lavanda/").content.decode()
        assert html.count('href="/glosario/perenne/"') == 1
        assert "Perenne</a>" in html

    def test_alias_matches(self, client):
        GlossaryTerm.objects.create(
            term="Especie invasora",
            slug="especie-invasora",
            short_definition="s",
            explanation="e",
            category="plantas",
            aliases=["invasora en Argentina"],
        )
        html = client.get("/catalogo/acacia-negra/").content.decode()
        assert 'href="/glosario/especie-invasora/"' in html

    def test_text_is_escaped(self, client):
        from apps.catalog.glosslink import GlossLinker

        GlossaryTerm.objects.create(
            term="pH", slug="ph", short_definition="s", explanation="e", category="suelo"
        )
        linker = GlossLinker()
        out = str(linker.link('<img src=x onerror="x"> pH 7'))
        assert "<img" not in out
        assert "&lt;img" in out
        assert 'href="/glosario/ph/"' in out
