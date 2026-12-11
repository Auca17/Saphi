"""ShareLink model: unguessable token, one link per space, revoke semantics."""

import string

import pytest
from django.db import IntegrityError

from apps.share.models import ShareLink
from apps.spaces.models import Space

pytestmark = pytest.mark.django_db

_URLSAFE = set(string.ascii_letters + string.digits + "-_")


class TestToken:
    def test_token_is_unguessable_length(self, share_link):
        """secrets.token_urlsafe(16) => 22 chars, ~128 bits of entropy."""
        assert len(share_link.token) >= 20
        assert set(share_link.token) <= _URLSAFE

    def test_tokens_differ_between_links(self, user, space, share_link):
        other_space = Space.objects.create(user=user, name="Fondo", width_cm=200, length_cm=200)
        link_b = ShareLink.issue(other_space)
        assert link_b.token != share_link.token

    def test_one_link_per_space(self, space):
        first = ShareLink.issue(space)
        again = ShareLink.issue(space)
        assert again.pk == first.pk
        assert again.token == first.token
        assert ShareLink.objects.count() == 1
        with pytest.raises(IntegrityError):
            ShareLink.objects.create(space=space)

    def test_revoke_deletes_the_link(self, share_link):
        share_link.delete()
        assert not ShareLink.objects.exists()


class TestRateLimit:
    def test_lookup_budget_spent(self, monkeypatch):
        from apps.share import rate_limit

        monkeypatch.setattr(rate_limit, "LOOKUP_LIMIT", 3)
        results = [rate_limit.lookup_limited("203.0.113.7") for _ in range(5)]
        assert results == [False, False, False, True, True]

    def test_budgets_are_per_ip(self, monkeypatch):
        from apps.share import rate_limit

        monkeypatch.setattr(rate_limit, "LOOKUP_LIMIT", 1)
        assert rate_limit.lookup_limited("198.51.100.9") is False
        assert rate_limit.lookup_limited("198.51.100.9") is True
        assert rate_limit.lookup_limited("192.0.2.44") is False
