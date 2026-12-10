"""Rate limiting for login-code requests, backed by database counters.

Two budgets are consumed on every request that passes validation:
per email (5 per 15 min) and per client IP (20 per hour). Counters are
fixed-window rows in RateLimitCounter, incremented atomically with F(),
so budgets are shared across workers, survive restarts, and keep their
window on every database. (Django's DatabaseCache was not usable: its
incr re-arms the default timeout and is not atomic.) A fixed window
allows up to twice the limit across a window boundary; accepted.
"""

import hashlib
import ipaddress
import time
from datetime import UTC, datetime

from django.conf import settings
from django.db.models import F

from .models import RateLimitCounter

EMAIL_LIMIT = 5
EMAIL_WINDOW_SECONDS = 15 * 60
IP_LIMIT = 20
IP_WINDOW_SECONDS = 60 * 60

# Code-verification budgets. These live in the cache (not on the
# EmailLoginCode row), so issuing a fresh code does NOT reset them — that
# is what bounds guessing across re-issued codes.
VERIFY_EMAIL_LIMIT = 10
VERIFY_IP_LIMIT = 30
VERIFY_WINDOW_SECONDS = 60 * 60

GMAIL_DOMAINS = {"gmail.com", "googlemail.com"}


def client_ip(request):
    """Real client IP: REMOTE_ADDR, or X-Forwarded-For counted from the right.

    XFF entries are attacker-controlled; only the rightmost
    TRUSTED_PROXY_HOPS entries were appended by proxies we trust. With the
    default of 0 hops the header is ignored entirely. On Render set it to 1:
    their proxy appends the client IP as the last entry.
    """
    remote = request.META.get("REMOTE_ADDR", "")
    candidate = remote
    hops = getattr(settings, "TRUSTED_PROXY_HOPS", 0)
    if hops > 0:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        chain = [part.strip() for part in forwarded.split(",") if part.strip()]
        if len(chain) >= hops:
            candidate = chain[-hops]
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        pass
    try:
        return str(ipaddress.ip_address(remote))
    except ValueError:
        return "unknown-remote"


def normalize_email(email):
    """Canonical form for rate-limit keys only — never the stored address.

    Gmail ignores dots in the local part and everything after a "+", so
    user.a+1@gmail.com and usera@gmail.com share one budget. googlemail.com
    is the same mailbox as gmail.com.
    """
    email = email.strip().lower()
    local, _, domain = email.partition("@")
    if domain in GMAIL_DOMAINS:
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


def _digest(value):
    """Short, fixed-length fingerprint so cache keys stay small and safe."""
    return hashlib.sha256(value.encode()).hexdigest()[:24]


def _spend(key, limit, window):
    """Count one hit against key's current window; True when already spent."""
    bucket = int(time.time() // window)
    bucket_key = f"{key}:{bucket}"
    expires_at = datetime.fromtimestamp((bucket + 1) * window, tz=UTC)
    RateLimitCounter.objects.get_or_create(key=bucket_key, defaults={"expires_at": expires_at})
    RateLimitCounter.objects.filter(key=bucket_key).update(count=F("count") + 1)
    count = RateLimitCounter.objects.values_list("count", flat=True).get(key=bucket_key)
    return count > limit


def code_request_limited(email, ip):
    """Spend both budgets for a code request; True when either is spent."""
    email_key = f"accounts:code:email:{_digest(normalize_email(email))}"
    ip_key = f"accounts:code:ip:{_digest(ip)}"
    spent_email = _spend(email_key, EMAIL_LIMIT, EMAIL_WINDOW_SECONDS)
    spent_ip = _spend(ip_key, IP_LIMIT, IP_WINDOW_SECONDS)
    return spent_email or spent_ip


def verify_attempt_limited(email, ip):
    """Spend the per-email and per-IP verify budgets; True when spent.

    Per code row, verification is already capped at MAX_ATTEMPTS — but an
    attacker can keep requesting new codes to reset that counter. These
    counters bound verify submissions per email (10/hour) and per client
    IP (30/hour) across code re-issues. A legitimate user who burned the
    budget with typos waits out the hour — see docs/accounts.md.
    """
    email_key = f"accounts:verify:email:{_digest(normalize_email(email))}"
    ip_key = f"accounts:verify:ip:{_digest(ip)}"
    spent_email = _spend(email_key, VERIFY_EMAIL_LIMIT, VERIFY_WINDOW_SECONDS)
    spent_ip = _spend(ip_key, VERIFY_IP_LIMIT, VERIFY_WINDOW_SECONDS)
    return spent_email or spent_ip
