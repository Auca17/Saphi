"""Content-Security-Policy for HTML pages.

Fonts, scripts and images are same-origin (self-hosted woff2, HTMX, plant
SVG). Weather is fetched on the server. Inline scripts get a per-request
nonce. Style attributes stay allowed because the templates use them.

Django admin ships its own inline scripts; a nonce policy would blank the
admin, so /admin/ is left without this header.
"""

import secrets

_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'nonce-{nonce}'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "font-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)
        if request.path.startswith("/admin/"):
            return response
        content_type = response.get("Content-Type", "")
        if content_type.startswith("text/html"):
            response["Content-Security-Policy"] = _POLICY.format(nonce=request.csp_nonce)
        return response
