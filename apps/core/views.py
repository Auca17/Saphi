"""Core views: health check, PWA surface, privacy page, app shell pages."""

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET

from apps.catalog.sowing import sowable
from apps.spaces import care
from apps.spaces.miniplan import mini_plan_svg
from apps.spaces.models import Space
from apps.spaces.overview import garden_overview
from apps.spaces.timeline import next_harvests, rows_once
from apps.waitlist.models import Zone
from apps.weather import services as wx
from apps.weather import views as wx_views
from apps.weather.models import Forecast

from .pwa import SHELL_STATIC, SHORTCUT_URLS, sw_version


def healthz(request):
    """Liveness probe for Render and uptime checks."""
    return HttpResponse("ok", content_type="text/plain")


# Private areas crawlers should skip: signed-in screens, the API, auth,
# admin and shared spaces (those are unlisted links, also sent noindex).
ROBOTS_DISALLOW = [
    "/admin/",
    "/api/",
    "/entrar/",
    "/salir/",
    "/salida/",
    "/inicio/",
    "/jardin/",
    "/cosecha/",
    "/espacios/",
    "/perfil/",
    "/guia/",
    "/clima/",
    "/cuenta-borrada/",
    "/p/",
    "/v/",
    "/l/",
    "/offline/",
]


@require_GET
def robots_txt(request):
    """robots.txt: keep private areas out of search, point to the sitemap."""
    lines = ["User-agent: *"]
    lines += [f"Disallow: {path}" for path in ROBOTS_DISALLOW]
    lines += ["", f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}", ""]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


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
    """Versioned service worker. Must live at / to control the whole scope."""
    response = render(
        request,
        "core/sw.js",
        {"sw_version": sw_version(), "shell_static": SHELL_STATIC, "shortcuts": SHORTCUT_URLS},
        content_type="application/javascript",
    )
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


@require_GET
def offline(request):
    """Friendly fallback the SW serves for pages never seen while online."""
    return render(request, "core/offline.html")


@login_required
def inicio(request):
    """Home tab: Hoy tasks + precautions, 5-day strip, Sembrá en <mes>."""
    today = timezone.localdate()
    user = request.user
    days = []
    if user.zone:
        days = list(Forecast.objects.filter(zone=user.zone, date__gte=today).order_by("date")[:5])
    # Dated weather precautions stay on top — a hail warning can't wait
    # for a sowing suggestion; care tasks fill in behind them.
    items = wx_views.todo_items(user, days)
    # One spaces query feeds both the care tasks and the space cards.
    spaces = care.user_spaces(user)
    items += care.care_tasks(user, today, spaces=spaces)
    # The space cards: a live top-down thumbnail of each plan plus a
    # labeled way into its roots view (the founder could not find it).
    for s in spaces[:4]:
        s.preview = mini_plan_svg(s, s.placements.all())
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
                "label": wx.day_label(d.date, today, short=True),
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
    # The little sky next to the greeting follows local time; on alert
    # days it takes the hazard tint so the weather reads at a glance.
    sky_kind = "day" if 7 <= hour < 18 else "dusk" if 18 <= hour < 21 else "night"
    sky_alert = bool(day_entries and day_entries[0]["date"] == today and day_entries[0]["alerts"])

    # Done rows still render (aria-checked) but rest inside the collapsed
    # 'Hechas hoy' tray — the open list only shows what still needs doing.
    pending = [i for i in items if not i["done"]]
    done_items = [i for i in items if i["done"]]

    # What to pick next, from the rows the care tasks already computed.
    upcoming = next_harvests(
        [{"space": s, "rows": rows_once(s, today)} for s in spaces if s.kind == Space.Kind.HARVEST]
    )
    # Desktop has room for the three readings that decide the watering.
    now = days[0] if days and days[0].date == today else None
    outside = (
        {
            "day": now,
            "air": wx.humidity_note(now),
            "water": wx.watering_note(now),
            "wind_pct": min(100, round(now.wind_gusts_kmh)),
            "water_pct": min(100, round((now.et0_mm or 0) * 10)),
        }
        if now
        else None
    )

    return render(
        request,
        "core/inicio.html",
        {
            "nav_active": "inicio",
            "greeting": greeting,
            "sky_kind": sky_kind,
            "sky_alert": sky_alert,
            "date_str": date_format(today, r"l j \d\e F").capitalize(),
            "zone_missing": not user.zone,
            "zone_label": user.get_zone_display() if user.zone else "",
            "zone_choices": Zone.choices,
            "days": day_entries,
            "items": items,
            "shown": pending if expanded else pending[:3],
            "done_items": done_items,
            "pending_count": len(pending),
            "expanded": expanded,
            "done_count": sum(1 for i in items if i["done"]),
            "sow": sowable(today.month)[:8],
            "upcoming": upcoming,
            "outside": outside,
            "overview": garden_overview(spaces),
            "month": date_format(today, "F"),
            "home_spaces": spaces[:4],
        },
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
