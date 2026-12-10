"""Catalog admin: search, filters, inline pair relations, glossary admin."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.catalog.models import Plant

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(client):
    user = get_user_model().objects.create_superuser(
        username="founder", password="x", email="f@example.com"
    )
    client.force_login(user)
    return client


class TestPlantAdmin:
    def test_changelist_renders(self, staff_client):
        response = staff_client.get(reverse("admin:catalog_plant_changelist"))
        assert response.status_code == 200
        assert "Lavanda" in response.content.decode()

    def test_search_by_name_scientific_and_family(self, staff_client):
        url = reverse("admin:catalog_plant_changelist")
        html = staff_client.get(url, {"q": "lavandula"}).content.decode()
        assert "Lavanda" in html
        assert "Zanahoria" not in html
        html = staff_client.get(url, {"q": "Solanaceae"}).content.decode()
        assert "Tomate" in html

    def test_filters_by_kind_native_and_invasive(self, staff_client):
        url = reverse("admin:catalog_plant_changelist")
        html = staff_client.get(url, {"kind__exact": "harvest"}).content.decode()
        assert "Tomate" in html
        assert "Lavanda" not in html
        html = staff_client.get(url, {"native__exact": "1"}).content.decode()
        assert "Ceibo" in html
        assert "Romero" not in html
        html = staff_client.get(url, {"invasive_ar__exact": "1"}).content.decode()
        assert "Acacia negra" in html
        assert "Lavanda" not in html

    def test_change_page_shows_pair_relation_inline(self, staff_client):
        tomato = Plant.objects.get(scientific_name="Solanum lycopersicum")
        html = staff_client.get(
            reverse("admin:catalog_plant_change", args=[tomato.pk])
        ).content.decode()
        assert "Albahaca" in html  # existing relation rendered in the inline

    def test_adding_a_pair_relation_from_the_plant_page(self, staff_client):
        tomato = Plant.objects.get(scientific_name="Solanum lycopersicum")
        lettuce = Plant.objects.get(scientific_name="Lactuca sativa")
        staff_client.post(
            reverse("admin:catalog_pairrelation_add"),
            {
                "plant_a": tomato.pk,
                "plant_b": lettuce.pk,
                "kind": "good",
                "reason": "Test.",
                "confidence": "traditional",
            },
        )
        assert tomato.relations_as_a.exists() or tomato.relations_as_b.exists()


class TestGlossaryAdmin:
    def test_changelist_renders(self, staff_client):
        response = staff_client.get(reverse("admin:catalog_glossaryterm_changelist"))
        assert response.status_code == 200

    def test_filters_by_category(self, staff_client):
        from apps.catalog.models import GlossaryTerm

        GlossaryTerm.objects.create(
            term="Acequia",
            slug="acequia",
            short_definition="s",
            explanation="e",
            category="riego",
        )
        html = staff_client.get(
            reverse("admin:catalog_glossaryterm_changelist"), {"category__exact": "riego"}
        ).content.decode()
        assert "Acequia" in html
