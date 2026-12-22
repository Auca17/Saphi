"""Share views: the public read-only plan page and its postal download.

`/p/<token>/` is the only public surface: it renders the space's top view
with species art, the plant list and the free-soil metric — never the
owner's email, other spaces, or edit endpoints. Lookups are rate-limited
per client IP to slow token enumeration, and every response is noindexed.
"""

import hashlib
import json
from collections import Counter

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST

from apps.accounts.rate_limit import client_ip
from apps.spaces.engine import stats_dict
from apps.spaces.models import Space
from apps.waitlist.models import Signup

from . import rate_limit
from .models import ShareLink
from .postal import postal_svg
from .rasterpng import svg_to_png
from .render import plan_svg

NOINDEX = {"X-Robots-Tag": "noindex"}
_POSTAL_TTL = 30 * 24 * 3600  # a month; the versioned key does the eviction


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
    # WhatsApp/Telegram show the space's postal as the link preview.
    ctx["postal_url"] = request.build_absolute_uri(reverse("share-postal-png", args=[token]))
    response = render(request, "share/public.html", ctx)
    response["X-Robots-Tag"] = NOINDEX["X-Robots-Tag"]
    return response


def _postal_key(link: ShareLink, ctx: dict, fmt: str) -> str:
    """Cache key versioned by everything that can change the postal:
    space + placement timestamps (and pk set, for deletions), the opt-in
    name flag, and the nursery credit."""
    parts = [
        str(link.pk),
        ctx["space"].updated_at.isoformat(),
        ",".join(f"{p.pk}:{p.updated_at.isoformat()}" for p in ctx["placements"]),
        str(link.show_name),
        ctx["owner_name"] or "",
        ctx["nursery_name"] or "",
        fmt,
    ]
    digest = hashlib.sha256("|".join(parts).encode()).hexdigest()[:32]
    return f"share:postal:{digest}"


def _postal(request, token, fmt: str):
    link = _lookup_link(request, token)
    if link is None:
        return _too_many()
    ctx = _share_context(link)
    key = _postal_key(link, ctx, fmt)
    data = cache.get(key)
    if data is None:
        svg = postal_svg(
            ctx["space"],
            ctx["placements"],
            stats=ctx["stats"],
            owner_name=ctx["owner_name"],
            nursery_name=ctx["nursery_name"],
        )
        data = svg.encode() if fmt == "svg" else svg_to_png(svg)
        cache.set(key, data, _POSTAL_TTL)
    slug = slugify(ctx["space"].name) or "patio"
    response = HttpResponse(data, content_type="image/svg+xml" if fmt == "svg" else "image/png")
    response["Content-Disposition"] = f'attachment; filename="saphi-{slug}.{fmt}"'
    response["X-Robots-Tag"] = NOINDEX["X-Robots-Tag"]
    # Defense in depth: even if the SVG is opened directly, nothing in it may
    # run script or fetch anything (fonts and images are embedded as data:).
    response["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; sandbox"
    )
    return response


@require_GET
def postal_svg_view(request, token):
    return _postal(request, token, "svg")


@require_GET
def postal_png_view(request, token):
    return _postal(request, token, "png")


def _payload(request) -> dict:
    """Owner endpoints take an optional JSON body; tolerate empty/invalid."""
    if not request.body:
        return {}
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


@login_required
@require_POST
def link_create(request, pk):
    """Issue (or fetch) the space's share link; `show_name` toggles the
    opt-in first-name display on the public page."""
    space = get_object_or_404(Space, pk=pk, user=request.user)
    data = _payload(request)
    link = ShareLink.issue(space)
    if "show_name" in data:
        value = data["show_name"]
        link.show_name = value is True or str(value).lower() in {"true", "1", "on"}
        link.save(update_fields=["show_name"])
    return JsonResponse(
        {
            "url": request.build_absolute_uri(reverse("share-public", args=[link.token])),
            "show_name": link.show_name,
        }
    )


@login_required
@require_POST
def link_revoke(request, pk):
    """ "Dejar de compartir": revoke — the link dies, the public URL 404s."""
    space = get_object_or_404(Space, pk=pk, user=request.user)
    ShareLink.objects.filter(space=space).delete()
    return JsonResponse({"revoked": True})
