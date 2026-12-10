"""Rate limiting for login-code requests, backed by Django's cache.

Two budgets are consumed on every request that passes validation:
per email (5 per 15 min) and per client IP (20 per hour). The default
locmem cache is enough for a single-instance deployment; a shared cache
(Redis/Memcached) is needed before running more than one instance.
"""

import hashlib

from django.core.cache import cache

EMAIL_LIMIT = 5
EMAIL_WINDOW_SECONDS = 15 * 60
IP_LIMIT = 20
IP_WINDOW_SECONDS = 60 * 60


def client_ip(request):
    """Best-effort client IP: first X-Forwarded-For hop, else REMOTE_ADDR."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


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
    digest = hashlib.sha256(email.encode()).hexdigest()[:24]
    spent_email = _spend(f"accounts:code:email:{digest}", EMAIL_LIMIT, EMAIL_WINDOW_SECONDS)
    spent_ip = _spend(f"accounts:code:ip:{ip}", IP_LIMIT, IP_WINDOW_SECONDS)
    return spent_email or spent_ip
