"""Core views: health check, PWA surface, privacy page, app shell pages."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET


def healthz(request):
    """Liveness probe for Render and uptime checks."""
    return HttpResponse("ok", content_type="text/plain")


@require_GET
def manifest(request):
    """PWA manifest, served from the site root."""
    return render(
        request,
        "core/manifest.webmanifest",
        content_type="application/manifest+json",
    )


@require_GET
def privacy(request):
    """Plain-Spanish privacy page (what is stored, why, how to delete)."""
    return render(request, "core/privacy.html", {"founder_email": settings.FOUNDER_CONTACT_EMAIL})


@require_GET
def service_worker(request):
    """Minimal service worker. Must live at / to control the whole scope."""
    response = render(request, "core/sw.js", content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


def _app_page(request, *, nav_active, page_title, message, show_logout=False):
    """Shared renderer for the four bottom-nav tabs."""
    return render(
        request,
        "core/app_page.html",
        {
            "nav_active": nav_active,
            "page_title": page_title,
            "message": message,
            "show_logout": show_logout,
        },
    )


@login_required
def inicio(request):
    """Home tab — placeholder until weather/tasks land (M3 part C / M4)."""
    return _app_page(
        request,
        nav_active="inicio",
        page_title=_("Inicio"),
        message=_("Acá van a vivir tus espacios, las tareas de hoy y el clima de Mendoza."),
    )


@login_required
def jardin(request):
    """Garden tab — the user's garden spaces + Nuevo espacio."""
    from apps.spaces.models import Space
    from apps.spaces.views import space_list

    return space_list(request, Space.Kind.GARDEN)


@login_required
def cosecha(request):
    """Harvest tab — the user's harvest spaces + Nuevo espacio."""
    from apps.spaces.models import Space
    from apps.spaces.views import space_list

    return space_list(request, Space.Kind.HARVEST)


@login_required
def perfil(request):
    """Profile tab — placeholder with the working sign-out form."""
    return _app_page(
        request,
        nav_active="perfil",
        page_title=_("Perfil"),
        message=_("Muy pronto: tu nivel, tu colección y los ajustes."),
        show_logout=True,
    )
