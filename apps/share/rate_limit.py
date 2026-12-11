"""Rate limit on public ``/p/<token>/`` lookups, to slow token enumeration.

Reuses the login-rate-limit pattern (apps.accounts.rate_limit): atomic
fixed-window counters on RateLimitCounter rows, keyed by client IP —
shared across workers and surviving restarts on every database.
"""

from apps.accounts.rate_limit import _digest, _spend

LOOKUP_LIMIT = 60
LOOKUP_WINDOW_SECONDS = 60 * 60


def lookup_limited(ip: str) -> bool:
    """Spend one lookup against the IP's window; True when already spent."""
    key = f"share:lookup:ip:{_digest(ip)}"
    return _spend(key, LOOKUP_LIMIT, LOOKUP_WINDOW_SECONDS)
