"""Client-IP resolution and rate-limit keys: XFF is attacker-controlled."""

import pytest
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory

from apps.accounts import rate_limit
from apps.accounts.models import EmailLoginCode
from apps.accounts.rate_limit import client_ip, code_request_limited, normalize_email

pytestmark = pytest.mark.django_db

EMAIL_URL = "/entrar/"


@pytest.fixture(autouse=True)
def _clear_rate_limit_cache():
    cache.clear()
    yield
    cache.clear()


def make_request(remote_addr="203.0.113.9", xff=None):
    meta = {"REMOTE_ADDR": remote_addr}
    if xff is not None:
        meta["HTTP_X_FORWARDED_FOR"] = xff
    return RequestFactory().get("/", **meta)


class TestClientIp:
    def test_xff_is_ignored_with_zero_trusted_hops(self, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        request = make_request(xff="1.2.3.4, 5.6.7.8")
        assert client_ip(request) == "203.0.113.9"

    def test_rightmost_xff_entry_with_one_trusted_hop(self, settings):
        settings.TRUSTED_PROXY_HOPS = 1
        request = make_request(xff="9.9.9.9, 1.2.3.4")
        assert client_ip(request) == "1.2.3.4"

    def test_two_trusted_hops_skip_two_entries(self, settings):
        settings.TRUSTED_PROXY_HOPS = 2
        request = make_request(xff="9.9.9.9, 1.2.3.4, 10.0.0.1")
        assert client_ip(request) == "1.2.3.4"

    def test_xff_shorter_than_hops_falls_back_to_remote_addr(self, settings):
        settings.TRUSTED_PROXY_HOPS = 2
        request = make_request(xff="1.2.3.4")
        assert client_ip(request) == "203.0.113.9"

    def test_invalid_xff_entry_falls_back_to_remote_addr(self, settings):
        settings.TRUSTED_PROXY_HOPS = 1
        request = make_request(xff="not-an-ip")
        assert client_ip(request) == "203.0.113.9"

    def test_invalid_remote_addr_falls_back_to_a_constant(self, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        request = make_request(remote_addr="garbage")
        assert client_ip(request) == "unknown-remote"

    def test_ipv6_client_is_accepted(self, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        request = make_request(remote_addr="2001:db8::1")
        assert client_ip(request) == "2001:db8::1"


class TestNormalizeEmail:
    def test_lowercases_and_strips(self):
        assert normalize_email("  Vecina@Example.COM ") == "vecina@example.com"

    def test_gmail_dots_and_plus_suffix_are_dropped(self):
        assert normalize_email("Fo.O+promo@gmail.com") == "foo@gmail.com"

    def test_googlemail_gets_the_same_treatment(self):
        assert normalize_email("fo.o+x@googlemail.com") == "foo@gmail.com"

    def test_non_gmail_keeps_dots_and_plus(self):
        assert normalize_email("fo.o+x@example.com") == "fo.o+x@example.com"


class TestCacheKeys:
    """Spy on _spend to inspect the keys budgets are charged against."""

    @pytest.fixture
    def spent_keys(self, monkeypatch):
        keys = []

        def spy(key, limit, window):
            keys.append(key)
            return True

        monkeypatch.setattr(rate_limit, "_spend", spy)
        return keys

    def test_ip_is_hashed_in_the_key(self, spent_keys):
        code_request_limited("vecina@example.com", "203.0.113.9")
        assert spent_keys
        assert all("203.0.113.9" not in key for key in spent_keys)

    def test_email_is_hashed_in_the_key(self, spent_keys):
        code_request_limited("vecina@example.com", "203.0.113.9")
        assert all("vecina@example.com" not in key for key in spent_keys)

    def test_gmail_variants_share_one_bucket(self, spent_keys):
        code_request_limited("fo.o+promo@gmail.com", "203.0.113.9")
        code_request_limited("foo@gmail.com", "203.0.113.9")
        email_keys = [k for k in spent_keys if ":email:" in k]
        assert len(set(email_keys)) == 1

    def test_different_ips_get_different_keys(self, spent_keys):
        code_request_limited("vecina@example.com", "203.0.113.9")
        code_request_limited("vecina@example.com", "198.51.100.4")
        ip_keys = [k for k in spent_keys if ":ip:" in k]
        assert len(set(ip_keys)) == 2


class TestSpoofedXffDoesNotBypass:
    """Rotating X-Forwarded-For must not reset the per-IP or per-email budget."""

    def test_email_limit_holds_despite_rotating_xff(self, client, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        for i in range(5):
            client.post(
                EMAIL_URL,
                {"email": "vecina@example.com"},
                HTTP_X_FORWARDED_FOR=f"10.0.0.{i}",
            )
        response = client.post(
            EMAIL_URL,
            {"email": "vecina@example.com"},
            HTTP_X_FORWARDED_FOR="10.1.2.3",
        )
        assert "Demasiados intentos" in response.content.decode()
        assert len(mail.outbox) == 5

    def test_ip_limit_holds_despite_rotating_xff(self, client, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        for i in range(20):
            client.post(
                EMAIL_URL,
                {"email": f"u{i}@example.com"},
                HTTP_X_FORWARDED_FOR=f"10.0.{i}.1",
            )
        response = client.post(
            EMAIL_URL,
            {"email": "u21@example.com"},
            HTTP_X_FORWARDED_FOR="10.9.9.9",
        )
        assert "Demasiados intentos" in response.content.decode()

    def test_gmail_variants_share_the_email_budget(self, client, settings):
        settings.TRUSTED_PROXY_HOPS = 0
        variants = [
            "fo.o@gmail.com",
            "foo+promo@gmail.com",
            "f.oo+promo@gmail.com",
            "f.o.o@gmail.com",
            "foo@googlemail.com",
        ]
        for variant in variants:
            client.post(EMAIL_URL, {"email": variant})
        response = client.post(EMAIL_URL, {"email": "foo@gmail.com"})
        assert "Demasiados intentos" in response.content.decode()
        # every variant still issues a real code row for its exact address
        assert EmailLoginCode.objects.count() == 5
        assert len(mail.outbox) == 5
