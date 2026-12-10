"""Verifying a login code: session creation, single use, next, logout."""

import re

import pytest
from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import EmailLoginCode

pytestmark = pytest.mark.django_db

EMAIL_URL = "/entrar/"
CODE_URL = "/entrar/codigo/"
LOGOUT_URL = "/salir/"


@pytest.fixture(autouse=True)
def _clear_rate_limit_cache():
    cache.clear()
    yield
    cache.clear()


def request_code(client, email="vecina@example.com"):
    """POST /entrar/ and return the 6-digit code sent in the email body."""
    client.post(EMAIL_URL, {"email": email})
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


def verify(client, code):
    return client.post(CODE_URL, {"code": code})


class TestVerify:
    def test_correct_code_logs_in_and_redirects_to_inicio(self, client):
        code = request_code(client)
        response = verify(client, code)
        assert response.status_code == 302
        assert response["Location"] == "/inicio/"
        assert response.wsgi_request.user.is_authenticated
        assert response.wsgi_request.user.email == "vecina@example.com"

    def test_new_email_creates_the_account_on_verification(self, client, django_user_model):
        code = request_code(client)
        verify(client, code)
        user = django_user_model.objects.get(email="vecina@example.com")
        assert not user.has_usable_password()

    def test_existing_email_logs_into_the_same_account(self, client, django_user_model):
        existing = django_user_model.objects.create_user("vieja@example.com")
        code = request_code(client, "vieja@example.com")
        verify(client, code)
        assert django_user_model.objects.count() == 1
        assert client.session["_auth_user_id"] == str(existing.pk)

    def test_post_without_pending_email_redirects_back(self, client):
        response = client.post(CODE_URL, {"code": "123456"})
        assert response.status_code == 302
        assert response["Location"] == EMAIL_URL

    def test_wrong_code_message(self, client):
        code = request_code(client)
        wrong = "000000" if code != "000000" else "111111"
        response = verify(client, wrong)
        html = response.content.decode()
        assert response.status_code == 200
        assert "Ese código no es válido o ya venció. Pedí uno nuevo." in html
        assert not response.wsgi_request.user.is_authenticated

    def test_expired_code_message(self, client):
        code = request_code(client)
        row = EmailLoginCode.objects.get()
        row.expires_at = timezone.now() - timezone.timedelta(seconds=1)
        row.save(update_fields=["expires_at"])
        response = verify(client, code)
        assert "Ese código no es válido o ya venció. Pedí uno nuevo." in response.content.decode()

    def test_five_wrong_attempts_lock_and_show_too_many(self, client):
        code = request_code(client)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(4):
            verify(client, wrong)
        response = verify(client, wrong)
        assert "Demasiados intentos. Esperá unos minutos y probá de nuevo." in (
            response.content.decode()
        )

    def test_locked_code_keeps_rejecting_the_real_code(self, client):
        code = request_code(client)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            verify(client, wrong)
        response = verify(client, code)
        assert response.status_code == 200
        assert not response.wsgi_request.user.is_authenticated

    def test_a_code_is_single_use(self, client):
        code = request_code(client)
        verify(client, code)
        client.logout()
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        response = verify(client, code)
        assert response.status_code == 200
        assert not response.wsgi_request.user.is_authenticated

    def test_malformed_code_shows_form_error(self, client):
        request_code(client)
        response = verify(client, "abc")
        assert "El código tiene 6 números." in response.content.decode()

    def test_pending_email_is_cleared_after_login(self, client):
        code = request_code(client)
        verify(client, code)
        assert "accounts_pending_email" not in client.session

    def test_user_deactivated_after_issuing_cannot_log_in(self, client, django_user_model):
        user = django_user_model.objects.create_user("baja@example.com")
        code = request_code(client, "baja@example.com")
        user.is_active = False
        user.save(update_fields=["is_active"])
        response = verify(client, code)
        assert response.status_code == 200
        assert not response.wsgi_request.user.is_authenticated


class TestVerifyBudgets:
    """Guessing is bounded across re-issued codes, not just per code."""

    MESSAGE = "Demasiados intentos. Esperá unos minutos y probá de nuevo."

    def test_email_verify_budget_survives_reissued_codes(self, client):
        # Ten wrong guesses across re-issued codes exhaust the per-email
        # verify budget; a fresh code — and even a correct guess — is then
        # rejected until the window passes.
        codes = [request_code(client) for _ in range(4)]
        wrong = "000000" if "000000" not in codes else "111111"
        for _ in range(10):
            verify(client, wrong)
        fresh = request_code(client)  # 5th issue still fits the request budget
        response = verify(client, fresh)
        assert self.MESSAGE in response.content.decode()
        assert not response.wsgi_request.user.is_authenticated

    def test_ip_verify_budget_is_shared_across_emails(self):
        from django.test import Client

        clients = [Client() for _ in range(4)]
        for index, c in enumerate(clients):
            code = request_code(c, f"vecina{index}@example.com")
            wrong = "000000" if code != "000000" else "111111"
            for _ in range(8):
                c.post(CODE_URL, {"code": wrong})
        # 32 verify posts from one IP > the 30/hour budget.
        response = clients[0].post(CODE_URL, {"code": "123456"})
        assert self.MESSAGE in response.content.decode()
        assert not response.wsgi_request.user.is_authenticated


class TestNextRedirect:
    def test_safe_next_is_used_after_login(self, client):
        client.get(EMAIL_URL, {"next": "/catalogo/"})
        code = request_code(client)
        response = verify(client, code)
        assert response["Location"] == "/catalogo/"

    def test_external_next_falls_back_to_inicio(self, client):
        client.get(EMAIL_URL, {"next": "https://evil.example/phish"})
        code = request_code(client)
        response = verify(client, code)
        assert response["Location"] == "/inicio/"


class TestSessionCookie:
    def test_cookie_settings(self):
        assert settings.SESSION_COOKIE_AGE == 60 * 24 * 60 * 60
        assert settings.SESSION_COOKIE_HTTPONLY is True
        assert settings.SESSION_COOKIE_SAMESITE == "Lax"

    def test_login_sets_httponly_lax_60day_cookie(self, client):
        code = request_code(client)
        response = verify(client, code)
        cookie = response.cookies["sessionid"]
        assert cookie["httponly"]
        assert cookie["samesite"] == "Lax"
        assert int(cookie["max-age"]) == 60 * 24 * 60 * 60

    def test_cookie_is_secure_when_the_flag_is_on(self, client, settings):
        settings.SESSION_COOKIE_SECURE = True
        code = request_code(client)
        response = verify(client, code)
        assert response.cookies["sessionid"]["secure"] is True


class TestLogout:
    def test_get_is_not_allowed(self, client):
        code = request_code(client)
        verify(client, code)
        assert client.get(LOGOUT_URL).status_code == 405

    def test_post_logs_out_and_redirects(self, client):
        code = request_code(client)
        verify(client, code)
        response = client.post(LOGOUT_URL)
        assert response.status_code == 302
        assert not response.wsgi_request.user.is_authenticated

    def test_csrf_is_enforced_on_forms(self, client):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        response = strict.post(EMAIL_URL, {"email": "vecina@example.com"})
        assert response.status_code == 403
