"""Template tags and the staff-only /arte/ gallery."""

import pytest
from django.contrib.auth import get_user_model
from django.template import Context, Template
from django.urls import reverse

from saphi_art import species_keys

User = get_user_model()

pytestmark = pytest.mark.django_db


def render(tpl: str) -> str:
    return Template("{% load art_tags %}" + tpl).render(Context())


class TestTags:
    def test_plant_art(self):
        out = render('{% plant_art "lavandula-angustifolia" "flor" %}')
        assert "<svg" in out and "Lavanda" in out and "Flor" in out

    def test_plant_art_size(self):
        out = render('{% plant_art "zea-mays" "brote" size=40 %}')
        assert 'width="40"' in out

    def test_growth_strip(self):
        out = render('{% growth_strip "solanum-lycopersicum" %}')
        assert ">Brote<" in out and ">Cosecha<" in out

    def test_plant_roots(self):
        out = render('{% plant_roots "daucus-carota" %}')
        assert "raíces" in out

    def test_unknown_species_raises(self):
        with pytest.raises(KeyError):
            render('{% plant_art "inventada" "flor" %}')

    def test_output_is_not_escaped(self):
        out = render('{% plant_art "zea-mays" "flor" %}')
        assert "&lt;svg" not in out


class TestGallery:
    url = "/arte/"

    def test_anonymous_redirects_to_login(self, client):
        response = client.get(self.url)
        assert response.status_code == 302
        assert "/admin/login/" in response["Location"] or "login" in response["Location"]

    def test_non_staff_redirects(self, client):
        user = User.objects.create_user("vecina@example.com", password="x" * 12, onboarding="done")
        client.force_login(user)
        assert client.get(self.url).status_code == 302

    def test_staff_gets_contact_sheet(self, client):
        user = User.objects.create_superuser(
            "founder@example.com", password="x" * 12, onboarding="done"
        )
        client.force_login(user)
        response = client.get(self.url)
        assert response.status_code == 200
        html = response.content.decode()
        for key in species_keys():
            assert key in html  # each species card is keyed
        assert html.count("<svg") >= 23 * 5  # 4 stages + roots per species
        assert "Brote" in html and "Cosecha" in html and "Madurez" in html
        assert "raíces" in html.lower() or "Raíces" in html

    def test_confusable_pairs_section(self, client):
        user = User.objects.create_superuser(
            "founder@example.com", password="x" * 12, onboarding="done"
        )
        client.force_login(user)
        html = client.get(self.url).content.decode()
        assert "Pares parecidos" in html
        assert "<span>lavandula-angustifolia</span>" not in html  # slug hidden

    def test_gallery_named_url(self):
        assert reverse("art-gallery") == self.url
