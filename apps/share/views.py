"""Share views: the public read-only plan page and its postal download.

`/p/<token>/` is the only public surface: it renders the space's top view
with species art, the plant list and the free-soil metric — never the
owner's email, other spaces, or edit endpoints. Lookups are rate-limited
per client IP to slow token enumeration, and every response is noindexed.
"""

from collections import Counter

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from apps.accounts.rate_limit import client_ip
from apps.spaces.engine import stats_dict
from apps.spaces.models import Space
from apps.waitlist.models import Signup

from . import rate_limit
from .models import ShareLink
from .render import plan_svg

NOINDEX = {"X-Robots-Tag": "noindex"}


def _too_many():
    return HttpResponse("Demasiadas consultas. Probá más tarde.", status=429)


def _lookup_link(request, token) -> ShareLink:
    if rate_limit.lookup_limited(client_ip(request)):
        return None
    return get_object_or_404(ShareLink.objects.select_related("space__user"), token=token)


def _signup_for(space: Space) -> Signup | None:
    """The owner's waitlist signup — source of the opt-in first name and
    the nursery credit ("Plantas de Vivero X" when they came from a QR)."""
    return Signup.objects.filter(email__iexact=space.user.email).select_related("nursery").first()


def _plant_rows(placements) -> list[dict]:
    """Species list for the public page: name, swatch color, total count."""
    counts = Counter()
    plants = {}
    for pl in placements:
        n = pl.count if pl.count is not None else (pl.plant.default_count or 1)
        counts[pl.plant_id] += n
        plants[pl.plant_id] = pl.plant
    rows = [{"name": p.name, "color": p.color, "count": counts[p.pk]} for p in plants.values()]
    rows.sort(key=lambda r: r["name"])
    return rows


def _share_context(link: ShareLink) -> dict:
    space = link.space
    placements = list(space.placements.select_related("plant"))
    signup = _signup_for(space)
    owner_name = None
    if link.show_name and signup and signup.name.strip():
        owner_name = signup.name.strip().split()[0]
    stats = stats_dict(space)
    return {
        "space": space,
        "link": link,
        "placements": placements,
        "stats": stats,
        # es-AR decimal comma, like Space.dims_label
        "free_soil_m2": f"{stats['free_soil_m2']:.1f}".replace(".", ","),
        "plants": _plant_rows(placements),
        "owner_name": owner_name,
        "nursery_name": signup.nursery.name if signup and signup.nursery_id else None,
    }


@require_GET
def public_space(request, token):
    link = _lookup_link(request, token)
    if link is None:
        return _too_many()
    ctx = _share_context(link)
    ctx["plan"] = plan_svg(ctx["space"], ctx["placements"])
    response = render(request, "share/public.html", ctx)
    response["X-Robots-Tag"] = NOINDEX["X-Robots-Tag"]
    return response
