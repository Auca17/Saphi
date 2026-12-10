"""Profile views (M5): the Perfil tab and the trophy achievements page."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views.decorators.http import require_GET

from . import services


@login_required
@require_GET
def logros(request):
    """Achievements live ONLY here, behind the profile's trophy icon."""
    chains = services.achievement_chains(request.user)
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
