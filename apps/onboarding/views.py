"""O1/O2: the three guided first-run steps, skip, and coach-mark dismiss.

The views stay thin: waitlist prefill, presets, suggestions and the
first-space creation all live in ``services``; here we only validate the
posted values and move the user through the funnel. Replaying the guide
from Perfil re-runs the same views — nothing depends on ``onboarding``
being pending except the funnel bookkeeping.
"""

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.spaces.models import Space
from apps.waitlist.models import Zone
from saphi_art.descriptors import SPECIES

from . import services
from .models import FunnelEvent

# Step 2 keeps the chosen space in the session until step 3 creates it.
SESSION_SPACE_KEY = "onb_space"

MIN_DIM_CM = 30
MAX_DIM_CM = 10000
MAX_PICKS = 3


def _space_groups():
    """The four space types with their friendly size presets, indexed."""
    return [
        {
            "type": space_type,
            "label": services.SPACE_TYPE_LABELS[space_type],
            "presets": [
                {"index": str(i), "label": label}
                for i, (label, _w, _l) in enumerate(services.SPACE_PRESETS[space_type])
            ],
        }
        for space_type in services.SPACE_TYPES
    ]


def _meters_to_cm(raw):
    """ "2,5" -> 250; returns None when the value is missing or not a number."""
    try:
        return round(float(raw.strip().replace(",", ".")) * 100)
    except (AttributeError, ValueError):
        return None


def _posted_dims(request, space_type):
    """Resolve the posted preset into (width_cm, length_cm), or None."""
    preset = request.POST.get("preset", "")
    if preset == "custom":
        width_cm = _meters_to_cm(request.POST.get("w_m", ""))
        length_cm = _meters_to_cm(request.POST.get("l_m", ""))
        if width_cm is None or length_cm is None:
            return None
        dims = (width_cm, length_cm)
    else:
        presets = services.SPACE_PRESETS[space_type]
        try:
            dims = presets[int(preset)][1:]
        except (IndexError, ValueError):
            return None
    if all(MIN_DIM_CM <= cm <= MAX_DIM_CM for cm in dims):
        return dims
    return None


def _saved_space(request):
    """The step-2 session payload, or None when it is missing or malformed."""
    saved = request.session.get(SESSION_SPACE_KEY)
    if (
        isinstance(saved, dict)
        and saved.get("type") in services.SPACE_TYPES
        and isinstance(saved.get("w"), int)
        and isinstance(saved.get("l"), int)
    ):
        return saved["type"], saved["w"], saved["l"]
    return None


@login_required
@require_http_methods(["GET", "POST"])
def guide(request):
    """Step 1 "¿Dónde estás?": zone picker, prefilled from the waitlist."""
    user = request.user
    signup = services.waitlist_signup(user)
    error = None
    if user.onboarding == "pending":
        FunnelEvent.record(user, FunnelEvent.Step.ONBOARDING_STARTED)
    if request.method == "POST":
        zone = request.POST.get("zone", "")
        if zone in Zone.values:
            user.zone = zone
            user.save(update_fields=["zone"])
            FunnelEvent.record(user, FunnelEvent.Step.STEP_1_DONE)
            return redirect("guide-space")
        error = _("Elegí una zona de la lista.")
    greeting = None
    if signup and signup.nursery:
        greeting = _("¡Qué bueno verte! Te anotaste desde %(vivero)s.") % {
            "vivero": signup.nursery.name
        }
    return render(
        request,
        "onboarding/paso_zona.html",
        {
            "step": 1,
            "zones": Zone.choices,
            "selected": user.zone or (signup.zone if signup else None),
            "greeting": greeting,
            "error": error,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def guide_space(request):
    """Step 2 "¿Qué espacio tenés?": type + friendly preset or custom dims."""
    user = request.user
    signup = services.waitlist_signup(user)
    if signup and signup.space_type in services.SPACE_TYPES:
        selected_type = signup.space_type
    else:
        selected_type = "patio"
    error = None
    preset = w_m = l_m = None
    if request.method == "POST":
        preset = request.POST.get("preset", "")
        w_m = request.POST.get("w_m", "")
        l_m = request.POST.get("l_m", "")
        space_type = request.POST.get("type", "")
        if space_type not in services.SPACE_TYPES:
            error = _("Elegí un tipo de espacio.")
        else:
            selected_type = space_type
            dims = _posted_dims(request, space_type)
            if dims is None:
                error = _(
                    "Elegí un tamaño o ingresá el ancho y el largo en metros, por ejemplo 2,5."
                )
            else:
                request.session[SESSION_SPACE_KEY] = {
                    "type": space_type,
                    "w": dims[0],
                    "l": dims[1],
                }
                FunnelEvent.record(user, FunnelEvent.Step.STEP_2_DONE)
                return redirect("guide-plants")
    return render(
        request,
        "onboarding/paso_espacio.html",
        {
            "step": 2,
            "groups": _space_groups(),
            "selected_type": selected_type,
            "preset": preset,
            "w_m": w_m or "",
            "l_m": l_m or "",
            "prev_url": "/guia/",
            "error": error,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def guide_plants(request):
    """Step 3 "Elegí 3 plantas": suggestions for the space + sowing month."""
    user = request.user
    saved = _saved_space(request)
    if request.method == "POST" and saved is None:
        return redirect("guide-space")
    space_type, width_cm, length_cm = saved or services.DEFAULT_PRESET
    kind = "harvest" if space_type == "huerta" else "garden"
    today = timezone.localdate()
    error = None
    if request.method == "POST":
        slugs = request.POST.getlist("plants")
        if 1 <= len(slugs) <= MAX_PICKS:
            space = services.create_first_space(user, space_type, width_cm, length_cm, slugs)
            FunnelEvent.record(user, FunnelEvent.Step.STEP_3_DONE)
            FunnelEvent.record(user, FunnelEvent.Step.COMPLETED)
            user.onboarding = "done"
            user.coach_mark = True
            user.save(update_fields=["onboarding", "coach_mark"])
            request.session.pop(SESSION_SPACE_KEY, None)
            return redirect("sandbox", pk=space.pk)
        error = _("Elegí entre 1 y 3 plantas.")
    month_name = date_format(today, "F")
    suggestions = []
    for i, plant in enumerate(
        services.suggest_compatible_plants(kind, width_cm, length_cm, today.month)
    ):
        if today.month in (plant.sowing_months or []):
            reason = _("Se siembra en %(mes)s") % {"mes": month_name}
        elif plant.native:
            reason = _("Nativa de Argentina")
        else:
            reason = ""
        suggestions.append(
            {
                "plant": plant,
                "art": plant.art_key if plant.art_key in SPECIES else None,
                "reason": reason,
                "checked": i < MAX_PICKS,
            }
        )
    return render(
        request,
        "onboarding/paso_plantas.html",
        {
            "step": 3,
            "suggestions": suggestions,
            "prev_url": "/guia/espacio/",
            "error": error,
        },
    )


@login_required
@require_POST
def guide_skip(request):
    """Bail out: onboarding never auto-shows again (replay still works)."""
    user = request.user
    FunnelEvent.record(user, FunnelEvent.Step.SKIPPED)
    user.onboarding = "skipped"
    user.save(update_fields=["onboarding"])
    request.session.pop(SESSION_SPACE_KEY, None)
    return redirect("inicio")


@login_required
@require_GET
def guide_tutorial(request):
    """Replay the plan tour (from Perfil) on the user's first space; with no
    space yet, the guided setup is the way to get one."""
    space = Space.objects.filter(user=request.user).order_by("pk").first()
    if space is None:
        return redirect("guide")
    return redirect(f"{reverse('sandbox', args=[space.pk])}?tutorial=1")


@login_required
@require_POST
def guide_coach_seen(request):
    """The plan tour was finished or skipped: clear the one-time flag."""
    request.user.coach_mark = False
    request.user.save(update_fields=["coach_mark"])
    return JsonResponse({"ok": True})
