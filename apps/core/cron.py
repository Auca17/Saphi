"""Daily housekeeping over HTTP, for hosts that schedule URLs (Vercel).

Runs the same management commands a classic cron would. The caller proves
itself with ``Authorization: Bearer <CRON_SECRET>``, the header Vercel adds
by itself; with no secret configured the endpoint always refuses.
"""

import logging

from django.conf import settings
from django.core.management import call_command
from django.http import JsonResponse
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)

DAILY_COMMANDS = ("purge_login_codes", "fetch_forecast")


def _authorized(request) -> bool:
    secret = settings.CRON_SECRET
    sent = request.headers.get("Authorization", "")
    return bool(secret) and constant_time_compare(sent, f"Bearer {secret}")


@never_cache
@require_GET
def daily(request):
    """Run every daily command; one failing never stops the others."""
    if not _authorized(request):
        return JsonResponse({"error": "unauthorized"}, status=401)
    results = {}
    for name in DAILY_COMMANDS:
        try:
            call_command(name)
            results[name] = "ok"
        except Exception:  # reported below; details stay in the server log
            logger.exception("daily cron: %s failed", name)
            results[name] = "failed"
    status = 500 if "failed" in results.values() else 200
    return JsonResponse(results, status=status)
