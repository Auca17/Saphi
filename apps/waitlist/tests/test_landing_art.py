"""Landing visuals: illustrated hero, benefit figures, success seedling.

These tests pin the experiment invariants too: the BUILD.md copy stays
verbatim and the form keeps its fields and order. Landing v2 moved the
waitlist to the end (founder brief: the Android download is the primary
action, the iOS waitlist sits under it), so the benefits now come first.
"""

import pytest

from apps.waitlist.models import Nursery

pytestmark = pytest.mark.django_db

VALID = {
    "name": "María",
    "whatsapp": "261 555 1234",
    "country": "AR",
    "zone": "capital",
    "space_type": "patio",
    "consent": "on",
}


@pytest.fixture
def nursery(db):
    return Nursery.objects.create(name="Vivero Los Álamos", slug="alamos", zone="maipu")


class TestCopyVerbatim:
    """Experiment copy is fixed — any wording drift fails here."""

    def test_landing_copy_strings(self, client):
        html = client.get("/").content.decode()
        for text in (
            "Planificá tu patio y enterate qué hacer cuando viene granizo",
            "Saphi te ayuda a elegir qué plantar, dónde, y cómo cuidarlo con el clima "
            "de Mendoza. Es gratis.",
            "Tu espacio a escala",
            "Avisos de granizo, Zonda y helada",
            "Qué sembrar cada mes",
            "Acepto que Saphi me escriba por WhatsApp o email sobre la app y el clima. "
            "Puedo darme de baja cuando quiera.",
            "Avisame",
        ):
            assert text in html

    def test_success_copy_strings(self, client):
        html = client.post("/", VALID).content.decode()
        assert "¡Listo!" in html
        assert (
            "Te escribimos cuando haya novedades. Mientras tanto, tapá tus "
            "plantas si viene granizo." in html
        )

    def test_nursery_recommendation_stays_prominent(self, client, nursery):
        html = client.get("/v/alamos/").content.decode()
        reco = html.index("Te lo recomienda Vivero Los Álamos")
        assert reco < html.index("<h1")


class TestStoryOrder:
    def test_benefits_and_android_cta_precede_the_waitlist(self, client):
        html = client.get("/").content.decode()
        assert html.index("Tu espacio a escala") < html.index('id="signup-box"')
        assert html.index("data-install-app") < html.index('id="signup-box"')

    def test_same_order_on_nursery_landing(self, client, nursery):
        html = client.get("/v/alamos/").content.decode()
        assert html.index("Tu espacio a escala") < html.index('id="signup-box"')

    def test_form_fields_keep_their_order(self, client):
        html = client.get("/").content.decode()
        fields = [
            "id_name",
            "id_country",
            "id_whatsapp",
            "id_email",
            "id_zone",
            "id_space_type",
            "id_irrigation",
            "id_consent",
        ]
        positions = [html.index(f'id="{f}"') for f in fields]
        assert positions == sorted(positions)


class TestHeroScene:
    def test_patio_scene_is_rendered(self, client):
        html = client.get("/").content.decode()
        assert 'class="patio"' in html

    def test_scene_has_soil_roots_and_reduced_motion_guard(self, client):
        html = client.get("/").content.decode()
        assert 'class="scene-roots"' in html
        assert "prefers-reduced-motion" in html

    def test_first_load_stays_light_and_self_contained(self, client):
        html = client.get("/").content.decode()
        # illustrations are inline SVG — no <img> or remote asset requests
        assert "<img" not in html
        assert 'src="http' not in html


class TestBenefitFigures:
    def test_each_benefit_has_a_matching_figure(self, client):
        html = client.get("/").content.decode()
        # "Tu espacio a escala": to-scale grid with two plant footprints
        assert 'class="scale-grid"' in html
        # "Avisos de granizo, Zonda y helada": the animated weather icons
        # (their animated parts: hail dots, zonda gust lines, frost flake)
        for part in ("wx-haild", "wx-gust", "wx-flake"):
            assert part in html
        # "Qué sembrar cada mes": a tiny brote -> cosecha strip
        assert 'class="sow-strip"' in html


class TestSuccessMoment:
    def test_signup_success_shows_the_growing_plant(self, client):
        html = client.post("/", VALID, headers={"HX-Request": "true"}).content.decode()
        assert 'class="success-art"' in html
        assert "Tomate" in html  # the plant's accessible title

    def test_full_post_page_also_shows_the_plant(self, client):
        html = client.post("/", VALID).content.decode()
        assert 'class="success-art"' in html
