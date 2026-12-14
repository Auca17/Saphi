"""Signup form: validation rules, HTMX success state, attribution."""

import re

import pytest

from apps.waitlist.models import Nursery, Signup

pytestmark = pytest.mark.django_db

VALID = {
    "name": "María",
    "whatsapp": "261 555 1234",
    "country": "AR",
    "zone": "capital",
    "space_type": "patio",
    "irrigation": "goteo",
    "interests": ["weather", "sow"],
    "consent": "on",
}


@pytest.fixture
def nursery(db):
    return Nursery.objects.create(name="Vivero X", slug="vivero-x", zone="capital")


def make_signup(**kwargs):
    from django.utils import timezone

    defaults = {
        "name": "Ana",
        "whatsapp": "+5492615551234",
        "zone": "capital",
        "space_type": "patio",
        "consent_at": timezone.now(),
        "source": "direct",
    }
    return Signup.objects.create(**{**defaults, **kwargs})


class TestContactField:
    def test_neither_whatsapp_nor_email_shows_error(self, client):
        response = client.post("/", {**VALID, "whatsapp": "", "email": ""})
        assert response.status_code == 200
        assert "Dejanos tu WhatsApp o tu email para avisarte." in response.content.decode()
        assert Signup.objects.count() == 0

    def test_whatsapp_only_signup_works(self, client):
        client.post("/", {**VALID, "email": ""})
        signup = Signup.objects.get()
        assert signup.whatsapp == "+5492615551234"
        assert signup.email is None
        assert signup.country == "AR"

    def test_email_only_signup_works_and_normalizes_lowercase(self, client):
        client.post("/", {**VALID, "whatsapp": "", "email": "Maria@Example.COM"})
        signup = Signup.objects.get()
        assert signup.whatsapp is None
        assert signup.email == "maria@example.com"

    def test_invalid_email_shows_error(self, client):
        response = client.post("/", {**VALID, "whatsapp": "", "email": "no-es-email"})
        assert "Revisá el email." in response.content.decode()
        assert Signup.objects.count() == 0

    def test_duplicate_phone_shows_message(self, client):
        make_signup()
        response = client.post("/", VALID)
        assert "Ya estás anotado con ese número." in response.content.decode()
        assert Signup.objects.count() == 1

    def test_duplicate_email_shows_message_even_with_different_case(self, client):
        make_signup(whatsapp=None, email="maria@example.com")
        response = client.post("/", {**VALID, "whatsapp": "", "email": "MARIA@example.com"})
        assert "Ya estás anotado con ese email." in response.content.decode()
        assert Signup.objects.count() == 1

    def test_same_email_and_phone_signups_coexist(self, client):
        client.post("/", VALID)
        client.post(
            "/",
            {**VALID, "name": "Juan", "whatsapp": "261 555 9999", "email": "juan@example.com"},
        )
        assert Signup.objects.count() == 2


class TestOneContactField:
    """Distill pass: one contact input, swapped between WhatsApp and email."""

    def test_whatsapp_is_the_only_contact_input_offered(self, client):
        html = client.get("/").content.decode()
        assert 'id="contact-whatsapp">' in html
        # the email alternative ships hidden — one field, not two boxes
        assert 'id="contact-email" hidden' in html

    def test_swap_button_offers_email_and_back(self, client):
        html = client.get("/").content.decode()
        assert "Prefiero que me escriban por email" in html
        assert "Prefiero que me escriban por WhatsApp" in html
        assert "data-contact-toggle" in html

    def test_the_either_or_suffixes_are_gone(self, client):
        html = client.get("/").content.decode()
        assert "o tu email" not in html
        assert "o tu WhatsApp" not in html

    def test_email_side_survives_a_failed_post(self, client):
        """A posted contact=email marker (or an email value) re-renders the
        email input visible instead of bouncing the user back to WhatsApp."""
        data = {**VALID, "whatsapp": "", "email": "ana@example.com", "contact": "email"}
        del data["consent"]
        html = client.post("/", data).content.decode()
        assert 'id="contact-email">' in html
        assert 'id="contact-whatsapp" hidden' in html


class TestOptionalDetails:
    """'Cómo regás' and 'Te interesa' live collapsed under 'Contame más'."""

    def test_optional_fields_move_into_a_collapsed_details(self, client):
        html = client.get("/").content.decode()
        assert "Contame más" in html
        # the form's own disclosure (the landing wraps the whole form in a
        # second one, "Avisame cuando salga para iPhone")
        body = re.search(r'<details class="field full more"[^>]*>(.*?)</details>', html, re.DOTALL)
        assert body, "no <details> block"
        assert 'id="id_irrigation"' in body.group(1)
        assert 'name="interests"' in body.group(1)

    def test_details_is_collapsed_by_default_and_before_the_button(self, client):
        html = client.get("/").content.decode()
        details = html.index('<details class="field full more"')
        assert "open" not in html[details : html.index(">", details)]
        assert details < html.index('id="id_consent"') < html.index('type="submit">Avisame')

    def test_details_opens_when_optional_data_was_posted(self, client):
        data = {**VALID}
        del data["consent"]
        html = client.post("/", data).content.decode()
        assert re.search(r'<details class="field full more"[^>]*\bopen\b', html)


class TestCountrySelector:
    def test_form_renders_a_country_select_defaulting_to_argentina(self, client):
        html = client.get("/").content.decode()
        assert 'name="country"' in html
        assert 'value="AR" selected' in html
        assert "+54" in html

    def test_closed_select_shows_the_compact_dial_code(self, client):
        """At 375 px the visible pill shows just "+54"; the full label lives
        in the native option list."""
        html = client.get("/").content.decode()
        assert 'class="dial"' in html
        assert 'id="id_dial_code">+54<' in html

    def test_option_text_is_country_name_plus_dial(self, client):
        html = client.get("/").content.decode()
        assert ">Argentina (+54)</option>" in html
        assert 'data-dial="+54"' in html

    def test_the_select_stays_native_and_labeled(self, client):
        html = client.get("/").content.decode()
        assert '<select name="country" id="id_country"' in html
        assert 'aria-label="País del número"' in html

    def test_foreign_number_uses_the_selected_country(self, client):
        client.post("/", {**VALID, "country": "CL", "whatsapp": "9 6123 4567"})
        signup = Signup.objects.get()
        assert signup.whatsapp == "+56961234567"
        assert signup.country == "CL"

    def test_invalid_number_for_a_non_ar_country_shows_the_generic_error(self, client):
        response = client.post("/", {**VALID, "country": "CL", "whatsapp": "123"})
        assert "no parece válido para ese país" in response.content.decode()
        assert Signup.objects.count() == 0

    def test_invalid_ar_number_keeps_the_rioplatense_error(self, client):
        response = client.post("/", {**VALID, "whatsapp": "123"})
        assert "tiene que ser un celular de Argentina" in response.content.decode()
        assert Signup.objects.count() == 0

    def test_explicit_international_number_works_regardless_of_selector(self, client):
        client.post("/", {**VALID, "country": "AR", "whatsapp": "+44 7911 123456"})
        assert Signup.objects.get().whatsapp == "+447911123456"


class TestCopy:
    def test_button_is_avisame_and_consent_mentions_email(self, client):
        html = client.get("/").content.decode()
        assert "Avisame" in html
        assert "WhatsApp o email" in html
        assert "Avisame por WhatsApp" not in html


class TestOtherValidationRules:
    def test_missing_consent_shows_error(self, client):
        data = {**VALID}
        del data["consent"]
        response = client.post("/", data)
        assert response.status_code == 200
        assert "Necesitamos tu permiso para escribirte." in response.content.decode()
        assert Signup.objects.count() == 0

    def test_missing_required_fields_show_errors(self, client):
        response = client.post("/", {"consent": "on"})
        html = response.content.decode()
        assert "Decinos tu nombre." in html
        assert "Elegí tu zona." in html
        assert "Contanos qué espacio tenés." in html


class TestSuccess:
    def test_valid_signup_creates_row_and_shows_success(self, client):
        response = client.post("/", VALID)
        assert response.status_code == 200
        html = response.content.decode()
        assert "¡Listo!" in html
        assert "Te escribimos cuando haya novedades." in html

        signup = Signup.objects.get()
        assert signup.whatsapp == "+5492615551234"
        assert signup.zone == "capital"
        assert signup.space_type == "patio"
        assert signup.irrigation == "goteo"
        assert signup.interests == ["weather", "sow"]
        assert signup.consent_at is not None
        assert signup.source == "direct"
        assert signup.nursery is None

    def test_htmx_post_returns_only_the_signup_box_partial(self, client):
        response = client.post("/", VALID, headers={"HX-Request": "true"})
        html = response.content.decode()
        assert 'id="signup-box"' in html
        assert "¡Listo!" in html
        assert "<!doctype html>" not in html.lower()

    def test_qr_signup_is_attributed_to_the_nursery(self, client, nursery):
        response = client.post("/v/vivero-x/", VALID)
        assert response.status_code == 200
        signup = Signup.objects.get()
        assert signup.nursery == nursery
        assert signup.source == "qr"

    def test_link_signup_uses_link_source(self, client, nursery):
        client.post("/l/vivero-x/", VALID)
        assert Signup.objects.get().source == "link"

    def test_ref_share_signup_uses_share_source(self, client):
        client.post("/?ref=share", VALID)
        assert Signup.objects.get().source == "share"

    def test_post_does_not_record_a_visit(self, client, nursery):
        from apps.waitlist.models import Visit

        client.post("/v/vivero-x/", VALID)
        assert Visit.objects.count() == 0

    def test_optional_fields_can_be_empty(self, client):
        data = {**VALID}
        del data["irrigation"], data["interests"]
        response = client.post("/", data)
        assert "¡Listo!" in response.content.decode()
        signup = Signup.objects.get()
        assert signup.irrigation == ""
        assert signup.interests == []
