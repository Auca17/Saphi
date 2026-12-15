"""Weather views: zone picker, precaution toggle, and the day-detail sheet."""

from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.waitlist.models import Zone

from . import services
from .models import Forecast, PrecautionDone


@require_POST
@login_required
def set_zone(request):
    """Save the user's zone from the 'Tu zona' picker on Inicio."""
    zone = request.POST.get("zone", "")
    if zone in Zone.values:
        request.user.zone = zone
        request.user.save(update_fields=["zone"])
    next_url = request.POST.get("next", "")
    # Local paths only — the same zone form lives on Perfil too (M5).
    if next_url.startswith("/") and url_has_allowed_host_and_scheme(next_url, {request.get_host()}):
        return redirect(next_url)
    return redirect("inicio")


def todo_items(user, days=None):
    """The Inicio 'Hoy' list: TODAY's precaution rows with done state.

    Precautions come from the plants in the user's spaces. Only today's
    precautions become rows — upcoming alert days are summarized in one
    'Esta semana' line under the list (see weather_extras.week_mentions).
    """
    today = timezone.localdate()
    if days is None:
        days = []
        if user.zone:
            days = list(
                Forecast.objects.filter(zone=user.zone, date__gte=today).order_by("date")[:5]
            )
    precs = services.precautions(days, services.user_plant_traits(user)) if days else []
    done = set(PrecautionDone.objects.filter(user=user).values_list("key", flat=True))
    by_date = {d.date: d for d in days}
    items = []
    for p in precs:
        if p.date != today:
            continue
        day = by_date.get(p.date)
        alerts = services.alerts_for_day(day) if day else []
        meta = services.day_label(p.date, today)
        if alerts:
            meta += " · " + ", ".join(services.ALERT_LABELS[a] for a in alerts)
        items.append(
            {
                "key": p.key,
                "kind": p.kind,
                "icon": services.ALERT_ICONS.get(p.kind.split("-")[0], "wx-rain"),
                "short": p.short,
                "title": p.title,
                "text": p.text,
                "meta": meta,
                "date": p.date,
                "done": p.key in done,
                "template": "weather/_todo_row.html",
            }
        )
    items.sort(key=lambda i: (i["date"], i["key"]))
    return items


@require_POST
@login_required
def toggle_precaution(request, key):
    """Flip a precaution's done checkbox; HTMX swaps the row, else redirect."""
    done, created = PrecautionDone.objects.get_or_create(user=request.user, key=key)
    if not created:
        done.delete()
    if request.headers.get("HX-Request") == "true":
        item = next((i for i in todo_items(request.user) if i["key"] == key), None)
        if item is None:
            raise Http404
        return render(request, "weather/_todo_row.html", {"item": item})
    return redirect("inicio")


@login_required
def day_detail(request, day):
    """The tappable day sheet: trio, alert explanation, plain advice."""
    try:
        target = date.fromisoformat(day)
    except ValueError:
        raise Http404 from None
    forecast = Forecast.objects.filter(zone=request.user.zone, date=target).first()
    if forecast is None:
        raise Http404
    today = timezone.localdate()
    alerts = services.alerts_for_day(forecast)
    plants = services.user_plant_traits(request.user)
    precs = [
        p
        for p in services.precautions(
            list(
                Forecast.objects.filter(zone=request.user.zone, date__gte=today).order_by("date")[
                    :5
                ]
            ),
            plants,
        )
        if p.date == target
    ]
    context = {
        "day": forecast,
        "label": services.day_label(target, today),
        "summary": services.summary_for_day(forecast),
        "humidity": services.humidity_note(forecast),
        "watering": services.watering_note(forecast),
        "icon": services.icon_for_day(forecast),
        "alerts": [
            {"title": services.alert_title(a), "why": services.ALERT_WHY[a]} for a in alerts
        ],
        "precautions": precs,
        "generic_advice": [] if precs else [services.ALERT_GENERIC[a] for a in alerts],
        "has_plants": bool(plants),
        "far_out": (target - today).days >= 3,
        "htmx": request.headers.get("HX-Request") == "true",
    }
    template = "weather/_day_panel.html" if context["htmx"] else "weather/day_page.html"
    return render(request, template, context)
