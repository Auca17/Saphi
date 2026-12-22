"""Profile views (M5): the Perfil tab and the trophy achievements page."""

from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.emails import send_account_deleted
from apps.spaces.models import HarvestEntry
from apps.waitlist.models import Signup, Zone

from . import services


@login_required
@require_GET
def perfil(request):
    """The real Perfil tab: level, plant collection and settings.

    Achievements are NOT rendered here — they live behind the trophy
    icon at /perfil/logros/ (founder requirement)."""
    user = request.user
    items = services.collection(user)
    placed = [i for i in items if i.placed]
    undiscovered = [i for i in items if not i.placed]
    stats = services.activity_stats(user)
    level = services.level_for_points(services.points_for(stats))
    # Greet by first name when the waitlist signup told it to us.
    signup = Signup.objects.filter(email__iexact=user.email).first()
    display_name = signup.name.split()[0] if signup and signup.name.strip() else ""
    return render(
        request,
        "gamification/perfil.html",
        {
            "nav_active": "perfil",
            "level": level,
            "space_count": stats["spaces"],
            "harvest_count": HarvestEntry.objects.filter(placement__space__user=user).count(),
            # filled length of the level ring inside the avatar (r=26 → C≈163.4)
            "ring_fill": f"{163.4 * level.pct:.1f}",
            "display_name": display_name,
            "placed_items": placed,
            # every silhouette stays one tap away behind 'Ver las N por descubrir'
            "undisc_items": undiscovered,
            "placed_count": len(placed),
            "total_species": len(items),
            "zone_choices": Zone.choices,
        },
    )


@login_required
@require_GET
def logros(request):
    """Achievements live ONLY here, behind the profile's trophy icon."""
    chains = services.achievement_chains(request.user)
    if "resumen" in request.GET:
        # the profile's side card asks for this after it loads: counting the
        # chains is slow and the page does not wait for it
        earned = [c for c in chains if c.tier]
        return render(
            request, "gamification/_earned.html", {"earned": earned, "following": chains[0]}
        )
    new = services.record_unlocks(request.user, chains)
    return render(
        request,
        "gamification/logros.html",
        {
            "nav_active": "perfil",
            "chains": chains,
            "new": new,
            "new_keys": {c.key for c, _t in new},
            "earned": sum(c.tier for c in chains),
            "total_tiers": len(chains) * 3,
        },
    )


@login_required
@require_GET
@never_cache
def datos(request):
    """'Descargar mis datos': a small honest JSON export of the account."""
    response = JsonResponse(
        services.export_data(request.user),
        json_dumps_params={"ensure_ascii": False, "indent": 2},
    )
    response["Content-Disposition"] = 'attachment; filename="saphi-datos.json"'
    return response


@login_required
@require_http_methods(["GET", "POST"])
def borrar(request):
    """'Borrar mi cuenta': GET shows the confirm screen (type your email);
    POST with the matching email erases everything and says goodbye."""
    if request.method == "POST":
        typed = request.POST.get("email", "").strip().lower()
        if typed == request.user.email.lower():
            email = request.user.email
            services.delete_account(request.user)
            send_account_deleted(email)
            logout(request)
            return redirect("adios")
        return render(
            request,
            "gamification/borrar.html",
            {"error": True, "has_signup": _has_signup(request.user)},
        )
    return render(request, "gamification/borrar.html", {"has_signup": _has_signup(request.user)})


def _has_signup(user) -> bool:
    """Whether a waitlist Signup row is keyed by this email — the confirm
    screen lists it so the copy matches what deletion actually erases."""
    return Signup.objects.filter(email__iexact=user.email).exists()


@require_GET
def adios(request):
    """Post-deletion goodbye page; public so the redirect just works."""
    return render(request, "gamification/adios.html")
