"""Rate-limit counters keep a fixed window on every backend (N1 regression).

Django's DatabaseCache re-arms the default timeout on every incr, so a
counter stored there expired 300 s after the last hit instead of at the
end of its window. Counters now live in the database with atomic updates.
"""

import pytest

from apps.accounts import rate_limit
from apps.accounts.models import RateLimitCounter

pytestmark = pytest.mark.django_db

WINDOW = rate_limit.VERIFY_WINDOW_SECONDS
LIMIT = rate_limit.VERIFY_EMAIL_LIMIT


@pytest.fixture
def clock(monkeypatch):
    now = {"t": 1_000 * WINDOW + 10.0}  # 10 s into a window
    monkeypatch.setattr(rate_limit.time, "time", lambda: now["t"])
    return now


def test_budget_survives_a_pause_longer_than_the_default_cache_timeout(clock):
    for _ in range(LIMIT):
        assert rate_limit._spend("k", LIMIT, WINDOW) is False
    clock["t"] += 301  # the old DatabaseCache bug: key gone after 300 s
    assert rate_limit._spend("k", LIMIT, WINDOW) is True


def test_budget_resets_in_the_next_window(clock):
    for _ in range(LIMIT + 1):
        rate_limit._spend("k", LIMIT, WINDOW)
    clock["t"] += WINDOW
    assert rate_limit._spend("k", LIMIT, WINDOW) is False


def test_counter_rows_expire_at_the_window_end(clock):
    rate_limit._spend("k", LIMIT, WINDOW)
    row = RateLimitCounter.objects.get()
    assert row.count == 1
    assert row.expires_at.timestamp() == 1_001 * WINDOW


def test_purge_removes_expired_counters(clock):
    from django.core.management import call_command

    rate_limit._spend("k", LIMIT, WINDOW)
    RateLimitCounter.objects.update(expires_at="2000-01-01T00:00:00Z")
    call_command("purge_login_codes")
    assert not RateLimitCounter.objects.exists()
