"""Template context shared by every page."""

from django.templatetags.static import static


def csp_nonce(request):
    """Expose the CSP nonce set by ContentSecurityPolicyMiddleware."""
    return {"csp_nonce": getattr(request, "csp_nonce", "")}


def link_preview(request):
    """Absolute URLs for the canonical link and the Open Graph card.

    Link previews (WhatsApp, Telegram, X) need absolute URLs. The canonical
    drops the query string so `?ref=` / `?theme=` variants count as one page.
    """
    return {
        "canonical_url": request.build_absolute_uri(request.path),
        "share_card_url": request.build_absolute_uri(static("icons/share-card.png")),
    }
