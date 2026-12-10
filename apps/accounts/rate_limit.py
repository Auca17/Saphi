"""Rate limiting for login-code requests, backed by Django's cache.

Two budgets are consumed on every request that passes validation:
per email (5 per 15 min) and per client IP (20 per hour). The default
locmem cache is enough for a single-instance deployment; production uses
the database cache (see CACHES in settings) so budgets are shared across
workers and survive restarts.
"""

import hashlib
import ipaddress

from django.conf import settings
from django.core.cache import cache

EMAIL_LIMIT = 5
EMAIL_WINDOW_SECONDS = 15 * 60
IP_LIMIT = 20
IP_WINDOW_SECONDS = 60 * 60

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
        return "0.0.0.0"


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
    """Count one hit against key; True when the budget is already spent."""
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window)
        count = 1
    return count > limit


def code_request_limited(email, ip):
    """Spend both budgets for a code request; True when either is spent."""
    email_key = f"accounts:code:email:{_digest(normalize_email(email))}"
    ip_key = f"accounts:code:ip:{_digest(ip)}"
    spent_email = _spend(email_key, EMAIL_LIMIT, EMAIL_WINDOW_SECONDS)
    spent_ip = _spend(ip_key, IP_LIMIT, IP_WINDOW_SECONDS)
    return spent_email or spent_ip
