"""Glossary: seeded terms (>=70, Mendoza-specific) and the /glosario/ pages."""

import pytest

from apps.catalog.models import GlossaryTerm

pytestmark = pytest.mark.django_db

REQUIRED_TERMS = [
    # Mendoza specifics
    "Zonda",
    "Granizo",
    "Helada tardía",
    "Malla antigranizo",
    "Acequia",
    "Riego por turno",
    "Turno de riego",
    "Suelo alcalino",
    "pH",
    "Caliche",
    "Salinidad",
    "Acolchado",
    "Compost",
    "Almácigo",
    "Trasplante",
    "Rusticar",
    "Marco de plantación",
    "Pleno sol",
    "Media sombra",
    "Alelopatía",
    "Especie invasora",
    "Nativa",
    "Polinizador",
    "Perenne",
    "Anual",
    "Bianual",
    "Caducifolia",
    "Poda",
    "Raíz pivotante",
    "Raíz fasciculada",
    "Maceta y drenaje",
    # Concepts the app itself uses
    "Espacio",
    "Sandbox",
    "Ubicación",
    "Huella",
    "Relación entre plantas",
    "Sombra proyectada",
    "Suelo libre",
]


class TestGlossarySeed:
    def test_at_least_70_terms(self):
        assert GlossaryTerm.objects.count() >= 70

    @pytest.mark.parametrize("term", REQUIRED_TERMS)
    def test_required_term_exists(self, term):
        assert GlossaryTerm.objects.filter(term__iexact=term).exists(), term

    def test_short_definitions_fit_200_chars(self):
        for term in GlossaryTerm.objects.all():
            assert len(term.short_definition) <= 200, term.term
            assert term.explanation
            assert term.slug

    def test_categories_are_valid(self):
        for term in GlossaryTerm.objects.all():
            assert term.category in GlossaryTerm.Category.values, term.term

    def test_related_terms_resolve(self):
        for term in GlossaryTerm.objects.all():
            for other in term.related_terms.all():
                assert other.pk != term.pk


class TestGlossaryPages:
    def test_index_lists_terms(self, client):
        response = client.get("/glosario/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Glosario" in html
        assert "Zonda" in html
        assert "Acequia" in html

    def test_search_filters_terms(self, client):
        html = client.get("/glosario/", {"q": "zonda"}).content.decode()
        assert "Zonda" in html
        assert "Acequia" not in html

    def test_category_filter(self, client):
        html = client.get("/glosario/", {"cat": "clima"}).content.decode()
        assert "Zonda" in html
        assert "Acequia" not in html

    def test_htmx_returns_partial(self, client):
        response = client.get("/glosario/", {"q": "zonda"}, headers={"HX-Request": "true"})
        assert "<html" not in response.content.decode()

    def test_letter_groups_stay_but_the_az_bar_is_gone(self, client):
        """The sticky A–Z index left (85-letter chrome over real content);
        the quiet letter group headers stay for scannability."""
        html = client.get("/glosario/").content.decode()
        assert 'id="letra-Z"' in html
        assert 'href="#letra-A"' not in html
        assert "Ir a la letra" not in html

    def test_rows_have_no_per_term_category_pill(self, client):
        """85 repeated pills were noise; the category chips on top keep
        the same job one tap away."""
        html = client.get("/glosario/").content.decode()
        assert 'class="pill plain"' not in html
        assert 'class="chip on"' in html  # "Todas" stays active

    def test_subtitle_speaks_criollo(self, client):
        html = client.get("/glosario/").content.decode()
        assert "Las palabras de la huerta, en criollo." in html
        assert "explicadas simple" not in html

    def test_term_detail(self, client):
        term = GlossaryTerm.objects.get(term="Zonda")
        response = client.get(f"/glosario/{term.slug}/")
        assert response.status_code == 200
        html = response.content.decode()
        assert term.short_definition in html
        assert term.explanation.split(".")[0] in html

    def test_term_detail_links_related_terms(self, client):
        zonda = GlossaryTerm.objects.get(term="Zonda")
        assert zonda.related_terms.exists()
        html = client.get(f"/glosario/{zonda.slug}/").content.decode()
        other = zonda.related_terms.first()
        assert other.term in html
        assert f"/glosario/{other.slug}/" in html

    def test_term_detail_links_related_plants(self, client):
        term = GlossaryTerm.objects.get(term="Especie invasora")
        assert term.related_plants.exists()
        html = client.get(f"/glosario/{term.slug}/").content.decode()
        assert "/catalogo/" in html

    def test_unknown_slug_is_404(self, client):
        assert client.get("/glosario/nada/").status_code == 404
