"""Requesting a login code: /entrar/ form, rate limits, no user enumeration."""

import re

import pytest
from django.core import mail
from django.core.cache import cache

from apps.accounts.models import EmailLoginCode

pytestmark = pytest.mark.django_db

EMAIL_URL = "/entrar/"
CODE_URL = "/entrar/codigo/"


@pytest.fixture(autouse=True)
def _clear_rate_limit_cache():
    cache.clear()
    yield
    cache.clear()


def post_email(client, email="vecina@example.com", **extra):
    return client.post(EMAIL_URL, {"email": email, **extra})


class TestRequestPage:
    def test_get_renders_email_form_with_csrf(self, client):
        response = client.get(EMAIL_URL)
        html = response.content.decode()
        assert response.status_code == 200
        assert 'name="email"' in html
        assert 'type="email"' in html
        assert 'autocomplete="email"' in html
        assert "csrfmiddlewaretoken" in html

    def test_authenticated_user_is_sent_to_inicio(self, client, django_user_model):
        user = django_user_model.objects.create_user("vecina@example.com")
        client.force_login(user)
        response = client.get(EMAIL_URL)
        assert response.status_code == 302
        assert response["Location"] == "/inicio/"


class TestRequestCode:
    def test_valid_email_issues_a_code_and_redirects(self, client):
        response = post_email(client)
        assert response.status_code == 302
        assert response["Location"] == CODE_URL
        assert EmailLoginCode.objects.filter(email="vecina@example.com").exists()

    def test_code_is_emailed_plain_spanish(self, client):
        post_email(client)
        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["vecina@example.com"]
        # the subject carries no code — it stays out of notifications,
        # previews and subject-line logging
        assert message.subject == "Tu código para entrar a Saphi"
        assert "10 minutos" in message.body
        assert "Si no lo pediste vos" in message.body
        # the code in the email body verifies against the stored hash
        digits = re.search(r"\b(\d{6})\b", message.body).group(1)
        assert digits not in message.subject
        row = EmailLoginCode.objects.get()
        assert row.verify(digits) == EmailLoginCode.Result.OK

    def test_email_normalization(self, client):
        post_email(client, "  Vecina@Example.COM ")
        assert EmailLoginCode.objects.filter(email="vecina@example.com").exists()
        assert mail.outbox[0].to == ["vecina@example.com"]

    def test_invalid_email_shows_error_and_sends_nothing(self, client):
        response = post_email(client, "no-es-email")
        assert response.status_code == 200
        assert "Revisá el email." in response.content.decode()
        assert not EmailLoginCode.objects.exists()
        assert len(mail.outbox) == 0

    def test_response_is_identical_for_new_and_existing_emails(self, client, django_user_model):
        django_user_model.objects.create_user("vieja@example.com")
        r_existing = post_email(client, "vieja@example.com")
        r_new = post_email(client, "nueva@example.com")
        assert r_existing.status_code == r_new.status_code == 302
        assert r_existing["Location"] == r_new["Location"] == CODE_URL
        # the user is only created on successful verification, not on request
        assert django_user_model.objects.filter(email="nueva@example.com").count() == 0
        assert len(mail.outbox) == 2

    def test_requesting_again_replaces_the_code(self, client):
        post_email(client)
        post_email(client)
        assert EmailLoginCode.objects.filter(email="vecina@example.com").count() == 1
        assert len(mail.outbox) == 2

    def test_pending_email_goes_to_the_session(self, client):
        post_email(client)
        assert client.session["accounts_pending_email"] == "vecina@example.com"


class TestInactiveUsers:
    """Inactive accounts get the same public response but no code."""

    def test_inactive_user_gets_same_response_and_no_email(self, client, django_user_model):
        django_user_model.objects.create_user("baja@example.com", is_active=False)
        response = post_email(client, "baja@example.com")
        assert response.status_code == 302
        assert response["Location"] == CODE_URL
        assert len(mail.outbox) == 0
        assert not EmailLoginCode.objects.filter(email="baja@example.com").exists()

    def test_inactive_user_cannot_verify_any_code(self, client, django_user_model):
        django_user_model.objects.create_user("baja@example.com", is_active=False)
        post_email(client, "baja@example.com")
        response = client.post(CODE_URL, {"code": "123456"})
        assert response.status_code == 200
        assert not response.wsgi_request.user.is_authenticated


class TestCodePage:
    def test_get_without_pending_email_redirects_back(self, client):
        response = client.get(CODE_URL)
        assert response.status_code == 302
        assert response["Location"] == EMAIL_URL

    def test_get_renders_code_form_for_the_pending_email(self, client):
        post_email(client)
        response = client.get(CODE_URL)
        html = response.content.decode()
        assert response.status_code == 200
        assert "vecina@example.com" in html
        assert 'name="code"' in html
        assert 'autocomplete="one-time-code"' in html
        assert 'inputmode="numeric"' in html
        assert "csrfmiddlewaretoken" in html

    def test_code_page_offers_a_new_code_link(self, client):
        post_email(client)
        html = client.get(CODE_URL).content.decode()
        assert EMAIL_URL in html


class TestNextParameter:
    def test_safe_next_is_remembered(self, client):
        client.get(EMAIL_URL, {"next": "/catalogo/"})
        post_email(client)
        assert client.session["accounts_next"] == "/catalogo/"

    def test_external_next_is_dropped(self, client):
        for bad in ("https://evil.example/x", "//evil.example/x", "javascript:alert(1)"):
            response = client.get(EMAIL_URL, {"next": bad})
            assert response.status_code == 200
            post_email(client)
            assert client.session.get("accounts_next") in (None, "")

    def test_relative_next_must_start_with_slash(self, client):
        client.get(EMAIL_URL, {"next": "catalogo"})
        post_email(client)
        assert client.session.get("accounts_next") in (None, "")


class TestRateLimits:
    MESSAGE = "Demasiados intentos. Esperá unos minutos y probá de nuevo."

    def test_email_is_limited_to_five_requests_per_window(self, client):
        for _ in range(5):
            post_email(client)
        response = post_email(client)
        assert response.status_code == 200
        assert self.MESSAGE in response.content.decode()
        assert len(mail.outbox) == 5

    def test_a_different_email_still_works_after_one_is_limited(self, client):
        for _ in range(5):
            post_email(client, "tope@example.com")
        response = post_email(client, "otra@example.com")
        assert response.status_code == 302

    def test_ip_is_limited_to_twenty_requests_per_window(self, client):
        for i in range(20):
            post_email(client, f"u{i}@example.com")
        response = post_email(client, "u21@example.com")
        assert response.status_code == 200
        assert self.MESSAGE in response.content.decode()
        assert len(mail.outbox) == 20

    def test_rate_limited_request_does_not_issue_a_code(self, client):
        for _ in range(5):
            post_email(client)
        code_hash = EmailLoginCode.objects.get().code_hash
        post_email(client)
        assert EmailLoginCode.objects.get().code_hash == code_hash
