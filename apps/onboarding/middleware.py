"""O1: brand-new users go through the guide before the app.

While ``user.onboarding == "pending"`` and the user still has no spaces,
any GET to an app page redirects to ``/guia/``. Public surfaces (landing,
catalog, glossary, privacy, QR/link arrivals, login) are exempt so the
guide never hijacks a page that works logged out. Account deletion and
data export are exempt too: privacy rights never wait for the tutorial. HTMX requests get an
``HX-Redirect`` header instead of a 302 (same trick as accounts._redirect).
"""

from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse

_EXEMPT_PREFIXES = (
    "/guia/",
    "/api/",
    "/admin/",
    "/entrar/",
    "/salir/",
    "/static/",
    "/media/",
    "/catalogo/",
    "/glosario/",
    "/v/",
    "/l/",
    "/privacidad/",
    # Privacy rights never wait for the tutorial.
    "/perfil/borrar/",
    "/perfil/datos.json",
    "/cuenta-borrada/",
)
_EXEMPT_EXACT = {
    "/",
    "/healthz",
    "/manifest.webmanifest",
    "/sw.js",
    "/favicon.ico",
    "/offline/",
    "/salida/",
}


class OnboardingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self._needs_guide(request):
            url = reverse("guide")
            if request.headers.get("HX-Request") == "true":
                response = HttpResponse()
                response["HX-Redirect"] = url
                return response
            return redirect(url)
        return self.get_response(request)

    @staticmethod
    def _needs_guide(request):
        if request.method != "GET":
            return False
        user = request.user
        if not (user.is_authenticated and user.onboarding == "pending"):
            return False
        if user.spaces.exists():
            return False
        path = request.path
        return path not in _EXEMPT_EXACT and not path.startswith(_EXEMPT_PREFIXES)
