"""Core views: health check, PWA surface, privacy page, app shell pages."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.text import slugify
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET

from apps.catalog.models import Plant
from apps.waitlist.models import Zone
from apps.weather import services as wx
from apps.weather import views as wx_views
from apps.weather.models import Forecast
from saphi_art.descriptors import SPECIES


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
    """Home tab: Hoy tasks + precautions, 5-day strip, Sembrá en <mes>."""
    today = timezone.localdate()
    user = request.user
    days = []
    if user.zone:
        days = list(Forecast.objects.filter(zone=user.zone, date__gte=today).order_by("date")[:5])
    items = wx_views.todo_items(user, days)
    expanded = "tareas" in request.GET

    day_entries = []
    for d in days:
        alerts = wx.alerts_for_day(d)
        label = wx.day_label(d.date, today)
        aria = f"{label}: {wx.summary_for_day(d)}, " + _("máxima %(hi)s y mínima %(lo)s grados") % {
            "hi": f"{d.temperature_max_c:g}",
            "lo": f"{d.temperature_min_c:g}",
        }
        if alerts:
            aria += ", " + wx.alert_title(alerts[0]).lower()
        day_entries.append(
            {
                "date": d.date,
                "label": label,
                "icon": wx.icon_for_day(d),
                "hi": d.temperature_max_c,
                "lo": d.temperature_min_c,
                "rain": d.precipitation_mm,
                "alerts": alerts,
                "primary": wx.ALERT_LABELS[alerts[0]] if alerts else "",
                "aria": aria,
            }
        )

    hour = timezone.localtime().hour
    greeting = (
        _("Buen día") if hour < 12 else _("Buenas tardes") if hour < 19 else _("Buenas noches")
    )

    # Crops sowable this month (southern hemisphere months are stored as-is).
    # Filtered in Python — JSONField contains works on Postgres, not SQLite.
    sow = []
    for p in Plant.objects.all():
        if today.month in (p.sowing_months or []):
            art_key = slugify(p.scientific_name)
            sow.append({"plant": p, "art": art_key if art_key in SPECIES else None})

    return render(
        request,
        "core/inicio.html",
        {
            "nav_active": "inicio",
            "greeting": greeting,
            "date_str": date_format(today, r"l j \d\e F").capitalize(),
            "zone_missing": not user.zone,
            "zone_label": user.get_zone_display() if user.zone else "",
            "zone_choices": Zone.choices,
            "days": day_entries,
            "items": items,
            "shown": items if expanded else items[:3],
            "expanded": expanded,
            "done_count": sum(1 for i in items if i["done"]),
            "sow": sow[:5],
            "month": date_format(today, "F"),
        },
    )


@login_required
def jardin(request):
    """Garden tab — the ornamental sandbox arrives in M3 part C."""
    return _app_page(
        request,
        nav_active="jardin",
        page_title=_("Jardín"),
        message=_("Muy pronto: acá vas a dibujar tu jardín a escala."),
    )


@login_required
def cosecha(request):
    """Harvest tab — the edible sandbox arrives in M3 part C."""
    return _app_page(
        request,
        nav_active="cosecha",
        page_title=_("Cosecha"),
        message=_("Muy pronto: acá vas a planificar tu huerta."),
    )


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
