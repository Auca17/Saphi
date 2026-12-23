"""JSON endpoints consumed by static/js/sandbox.js.

Every view is login-required, scoped to request.user (other users' objects
404), and re-runs saphi_rules so the response always carries fresh issues +
stats. JSON bodies only; CSRF enforced by Django's middleware.
"""

import json

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.catalog.models import Plant

from .engine import compute_issues, find_free_spot, stats_dict, sun_hours_dict, to_rules_space
from .harvests import clean_harvest
from .models import GroundZone, HarvestEntry, Placement, ShadeObject, Space
from .serializers import (
    harvest_dict,
    marker_set,
    placement_dict,
    roots_payload,
    shade_dict,
    sheet_payload,
    space_dict,
    space_state,
    zone_dict,
)
from .validation import (
    DEPTH_MAX_CM,
    DEPTH_MIN_CM,
    MSG_DEPTH,
    MSG_SIDE,
    SIDE_MAX_CM,
    SIDE_MIN_CM,
)


def _json(request):
    if not request.body:
        return {}
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _bad(msg, status=400):
    return JsonResponse({"error": msg}, status=status)


def _space(request, pk):
    return get_object_or_404(Space, pk=pk, user=request.user)


def _num(data, key, lo, hi, required=False):
    """Validate data[key] as a number in [lo, hi]; return (value, error)."""
    raw = data.get(key)
    if raw is None:
        return None, _("%(k)s es obligatorio.") % {"k": key} if required else None
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return None, _("%(k)s debe ser un número.") % {"k": key}
    if not lo <= raw <= hi:
        return None, _("%(k)s debe estar entre %(lo)s y %(hi)s.") % {"k": key, "lo": lo, "hi": hi}
    return raw, None


def _refresh(space, extra=None):
    # Convert once: issues and stats share the same rules.Space so each
    # mutation costs one placements query, not three.
    rs = to_rules_space(space)
    issues = compute_issues(space, rs)
    out = {
        "ok": True,
        "issues": issues,
        "stats": stats_dict(space, issues, rs),
        "sun_hours": sun_hours_dict(rs),
    }
    if extra:
        out.update(extra)
    return out


@require_GET
def markers_view(request, kind):
    """Every drawing a space of `kind` can place (S6). Public catalog art,
    versioned by content: the current ?v= is cached for a year."""
    if kind not in Space.Kind.values:
        raise Http404
    body, version = marker_set(kind)
    res = HttpResponse(body, content_type="application/json")
    if request.GET.get("v") == version:
        res["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        res["Cache-Control"] = "no-cache"
    return res


@login_required
@require_GET
def space_state_view(request, pk):
    return JsonResponse(space_state(_space(request, pk)))


@login_required
@require_http_methods(["PATCH", "DELETE"])
def space_view(request, pk):
    space = _space(request, pk)
    if request.method == "DELETE":
        space.delete()
        return JsonResponse({"ok": True})

    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    old_size = (space.width_cm, space.length_cm)
    errors = {}

    if "name" in data:
        name = str(data["name"]).strip()
        if not 1 <= len(name) <= 60:
            errors["name"] = _("Entre 1 y 60 caracteres.")
        else:
            space.name = name
    for key, field in (("w", "width_cm"), ("l", "length_cm")):
        if key in data:
            v, err = _num(data, key, SIDE_MIN_CM, SIDE_MAX_CM, required=True)
            if err:
                # the Detalles size form shows this under the input (S1)
                errors[key] = str(MSG_SIDE)
            else:
                setattr(space, field, int(v))
    if "depth" in data:
        if data["depth"] is None:
            space.depth_cm = None
        else:
            v, err = _num(data, "depth", DEPTH_MIN_CM, DEPTH_MAX_CM)
            if err:
                errors["depth"] = str(MSG_DEPTH)
            else:
                space.depth_cm = int(v)
    if "cell" in data:
        v, err = _num(data, "cell", 5, 50, required=True)
        if err:
            errors["cell"] = err
        else:
            space.cell_size_cm = int(v)
    if "orientation" in data:
        if data["orientation"] is None:
            space.orientation_deg = None
        else:
            v, err = _num(data, "orientation", 0, 359)
            if err:
                errors["orientation"] = err
            else:
                space.orientation_deg = int(v)
    if "irrigation" in data:
        if data["irrigation"] not in dict(Space.Irrigation.choices):
            errors["irrigation"] = _("Opción inválida.")
        else:
            space.irrigation = data["irrigation"]
    if "season" in data:
        if data["season"] not in dict(Space.Season.choices):
            errors["season"] = _("Opción inválida.")
        else:
            space.season = data["season"]
    if "soil_ph" in data:
        if data["soil_ph"] is None:
            space.soil_ph = None
        else:
            v, err = _num(data, "soil_ph", 3.5, 10)
            if err:
                errors["soil_ph"] = err
            else:
                space.soil_ph = v

    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    space.save()
    if (space.width_cm, space.length_cm) != old_size:
        _fit_zones(space, *old_size)
    zones = [zone_dict(z) for z in space.zones.all()]
    return JsonResponse(_refresh(space, {"space": space_dict(space), "zones": zones}))


# --- placements --------------------------------------------------------


def _bounds_error(space, x, y, sx, sy):
    """x/y must keep the (possibly asymmetric) footprint inside the space."""
    if not (sx / 2 <= x <= space.width_cm - sx / 2):
        return _("La posición X debe estar entre %(a)s y %(b)s cm.") % {
            "a": round(sx / 2),
            "b": round(space.width_cm - sx / 2),
        }
    if not (sy / 2 <= y <= space.length_cm - sy / 2):
        return _("La posición Y debe estar entre %(a)s y %(b)s cm.") % {
            "a": round(sy / 2),
            "b": round(space.length_cm - sy / 2),
        }
    return None


def _placement_fields(space, data, plant=None, pl=None):
    """Shared create/patch validation. Returns (values dict, errors dict)."""
    vals, errors = {}, {}
    for key, lo, hi in (
        ("x", 0, space.width_cm),
        ("y", 0, space.length_cm),
        ("sx", 5, space.width_cm),
        ("sy", 5, space.length_cm),
        ("h", 5, 1500),
        ("pot", 8, 200),
        ("count", 1, 99),
    ):
        if key not in data:
            continue
        if key == "pot" and data[key] is None:
            vals["pot_diameter_cm"] = None
            continue
        if key == "count" and data[key] is None:
            # undo replays a full snapshot; most placements have no count
            vals["count"] = None
            continue
        v, err = _num(data, key, lo, hi)
        if err:
            errors[key] = err
        else:
            vals[
                {
                    "x": "x_cm",
                    "y": "y_cm",
                    "sx": "spread_x_cm",
                    "sy": "spread_y_cm",
                    "h": "height_cm",
                    "pot": "pot_diameter_cm",
                    "count": "count",
                }[key]
            ] = int(v) if key in ("pot", "count") else v
    if "pot_shape" in data:
        if data["pot_shape"] not in ("", *Placement.PotShape.values):
            errors["pot_shape"] = _("Opción inválida.")
        else:
            vals["pot_shape"] = data["pot_shape"]
    if "planted_at" in data:
        from django.utils.dateparse import parse_date

        d = parse_date(str(data["planted_at"]))
        if d is None and data["planted_at"] is not None:
            errors["planted_at"] = _("Fecha inválida (usá AAAA-MM-DD).")
        else:
            vals["planted_at"] = d
    if "stage_own" in data:
        stage = data["stage_own"] or ""
        if stage not in ("", *Placement.Stage.values):
            errors["stage_own"] = _("Elegí una etapa de la lista.")
        elif pl is None or stage != pl.stage or data.get("stage_seen"):
            # a new mark, or "todavía no": the reminder starts counting again
            vals["stage"] = stage
            vals["stage_set_at"] = timezone.localdate() if stage else None
    if "notes" in data:
        vals["notes"] = str(data["notes"])[:500]

    if errors:
        return vals, errors
    # Bounds check against the post-update footprint. Create without a
    # position skips it: find_free_spot places the plant inside the space.
    base = plant if plant is not None else pl.plant
    sx = vals.get("spread_x_cm", pl.sx if pl else base.spread_x_cm_max)
    sy = vals.get("spread_y_cm", pl.sy if pl else base.spread_y_cm_max)
    if any(k in vals for k in ("x_cm", "y_cm", "spread_x_cm", "spread_y_cm")):
        x = vals.get("x_cm", pl.x_cm if pl else None)
        y = vals.get("y_cm", pl.y_cm if pl else None)
        if x is not None and y is not None:
            err = _bounds_error(space, x, y, sx, sy)
            if err:
                errors["x"] = err
    return vals, errors


@login_required
@require_POST
def placement_create_view(request, pk):
    space = _space(request, pk)
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))

    plant = Plant.objects.filter(slug=data.get("pid"), kind=space.kind).first()
    if plant is None:
        return _bad(_("Especie desconocida o de otra categoría."))

    vals, errors = _placement_fields(space, data, plant=plant)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)

    if "x_cm" not in vals or "y_cm" not in vals:
        sx = vals.get("spread_x_cm", plant.spread_x_cm_max)
        sy = vals.get("spread_y_cm", plant.spread_y_cm_max)
        spot = find_free_spot(space, sx, sy)
        vals["x_cm"] = spot.x_cm
        vals["y_cm"] = spot.y_cm

    pl = Placement.objects.create(space=space, plant=plant, **vals)
    return JsonResponse(_refresh(space, {"placement": placement_dict(pl)}), status=201)


@login_required
@require_http_methods(["PATCH", "DELETE"])
def placement_view(request, pk, pid):
    space = _space(request, pk)
    pl = get_object_or_404(space.placements.select_related("plant"), pk=pid)
    if request.method == "DELETE":
        pl.delete()
        return JsonResponse(_refresh(space))

    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    vals, errors = _placement_fields(space, data, pl=pl)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    for k, v in vals.items():
        setattr(pl, k, v)
    with transaction.atomic():
        pl.save()
    return JsonResponse(_refresh(space, {"placement": placement_dict(pl)}))


@login_required
@require_GET
def placement_sheet_view(request, pk, pid):
    space = _space(request, pk)
    pl = get_object_or_404(space.placements.select_related("plant"), pk=pid)
    return JsonResponse(sheet_payload(pl))


# --- hand-drawn shade (S7) ---------------------------------------------

SHADE_MIN_CM = 10
# Walls, roofs and trees may stand off the bed (a medianera on one side,
# the neighbour's tree): up to this far out, so their shadow still counts.
SHADE_MARGIN_CM = 500
HEIGHT_MIN_CM, HEIGHT_MAX_CM = 30, 3000


def _shade_fields(space, data, sh=None):
    """Shared create/patch validation for shade objects. Returns the merged
    values (model field names) and a per-field errors dict.

    Solid kinds (wall, roof, tree) take a footprint that may stick out of
    the bed by SHADE_MARGIN_CM and a height; the sun decides their hours.
    A cloth stays over the bed with its hours and blocked %."""
    cur = {
        f: getattr(sh, f) if sh else None
        for f in (
            "kind",
            "x_cm",
            "y_cm",
            "width_cm",
            "length_cm",
            "from_hour",
            "to_hour",
            "blocks_pct",
            "height_cm",
        )
    }
    errors = {}
    if "kind" in data or sh is None:
        if data.get("kind") not in ShadeObject.Kind.values:
            errors["kind"] = _("Elegí pared, techo, árbol o media sombra.")
            return cur, errors
        cur["kind"] = data["kind"]
    solid = cur["kind"] in ShadeObject.SOLID
    m = SHADE_MARGIN_CM if solid else 0
    fields = [
        ("x", "x_cm", -m, space.width_cm + m - SHADE_MIN_CM),
        ("y", "y_cm", -m, space.length_cm + m - SHADE_MIN_CM),
        ("w", "width_cm", SHADE_MIN_CM, space.width_cm + 2 * m),
        ("l", "length_cm", SHADE_MIN_CM, space.length_cm + 2 * m),
    ]
    if not solid:
        fields += [("from", "from_hour", 0, 23), ("to", "to_hour", 1, 24)]
    for key, field, lo, hi in fields:
        if key not in data and sh is not None:
            continue
        v, err = _num(data, key, lo, hi, required=True)
        if err:
            errors[key] = err
        else:
            cur[field] = int(v)
    if solid:
        if "h" in data or cur["height_cm"] is None:
            raw = data.get("h", ShadeObject.DEFAULT_HEIGHT_CM[cur["kind"]])
            v, err = _num({"h": raw}, "h", HEIGHT_MIN_CM, HEIGHT_MAX_CM, required=True)
            if err:
                errors["h"] = _("La altura va de 0,3 a 30 m.")
            else:
                cur["height_cm"] = int(v)
        cur["from_hour"], cur["to_hour"], cur["blocks_pct"] = 0, 24, 100
    else:
        cur["height_cm"] = None
    if not errors:
        if cur["x_cm"] + cur["width_cm"] > space.width_cm + m:
            errors["x"] = _("La sombra se sale del espacio por el costado.")
        if cur["y_cm"] + cur["length_cm"] > space.length_cm + m:
            errors["y"] = _("La sombra se sale del espacio por abajo.")
        if not solid and cur["from_hour"] >= cur["to_hour"]:
            errors["to"] = _("La hora de fin tiene que ser después de la de inicio.")
    if not solid:
        if "pct" in data or sh is None or sh.kind != ShadeObject.Kind.CLOTH:
            pct = data.get("pct", 50)
            if pct not in ShadeObject.CLOTH_PRESETS or isinstance(pct, bool):
                errors["pct"] = _("La media sombra se vende de 35, 50, 65 u 80 %.")
            else:
                cur["blocks_pct"] = pct
    return cur, errors


@login_required
@require_POST
def shade_create_view(request, pk):
    space = _space(request, pk)
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    vals, errors = _shade_fields(space, data)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    sh = ShadeObject.objects.create(space=space, **vals)
    return JsonResponse(_refresh(space, {"shade": shade_dict(sh)}), status=201)


@login_required
@require_http_methods(["PATCH", "DELETE"])
def shade_view(request, pk, sid):
    space = _space(request, pk)
    sh = get_object_or_404(space.shades, pk=sid)
    if request.method == "DELETE":
        sh.delete()
        return JsonResponse(_refresh(space))
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    vals, errors = _shade_fields(space, data, sh=sh)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    for k, v in vals.items():
        setattr(sh, k, v)
    sh.save()
    return JsonResponse(_refresh(space, {"shade": shade_dict(sh)}))


# --- ground zones (the plot's shape, pool, patio...) --------------------


def _fit_zones(space, old_w, old_l):
    """Keep every zone inside a space whose size changed. A cut-out that
    touched the right or bottom edge follows it, so an L stays an L."""
    for z in space.zones.all():
        was = (z.x_cm, z.y_cm, z.width_cm, z.length_cm)
        for at, size, old, new in (
            ("x_cm", "width_cm", old_w, space.width_cm),
            ("y_cm", "length_cm", old_l, space.length_cm),
        ):
            edge = z.kind == GroundZone.Kind.OUT and getattr(z, at) + getattr(z, size) == old
            fit = min(getattr(z, size), new)
            setattr(z, size, fit)
            if edge and getattr(z, at) > 0:
                setattr(z, at, new - fit)
            else:
                setattr(z, at, min(getattr(z, at), new - fit))
        if (z.x_cm, z.y_cm, z.width_cm, z.length_cm) != was:
            z.save()


ZONE_MIN_CM = 10
ZONE_LIMIT = 40  # plenty for a garden; keeps the soil sampling cheap


def _zone_fields(space, data, z=None):
    """Shared create/patch validation: a rectangle inside the space."""
    names = ("kind", "x_cm", "y_cm", "width_cm", "length_cm", "round")
    cur = {f: getattr(z, f) if z else None for f in names}
    errors = {}
    if z is None:
        if data.get("kind") not in GroundZone.Kind.values:
            return cur, {"kind": _("Elegí qué hay en esa parte del terreno.")}
        cur["kind"] = data["kind"]
    for key, field, lo, hi in (
        ("x", "x_cm", 0, space.width_cm - ZONE_MIN_CM),
        ("y", "y_cm", 0, space.length_cm - ZONE_MIN_CM),
        ("w", "width_cm", ZONE_MIN_CM, space.width_cm),
        ("l", "length_cm", ZONE_MIN_CM, space.length_cm),
    ):
        if key not in data and z is not None:
            continue
        v, err = _num(data, key, lo, hi, required=True)
        if err:
            errors[key] = err
        else:
            cur[field] = int(v)
    if "round" in data or z is None:
        cur["round"] = data.get("round") is True and cur["kind"] in GroundZone.CAN_BE_ROUND
    if not errors:
        if cur["x_cm"] + cur["width_cm"] > space.width_cm:
            errors["w"] = _("Se sale del espacio por el costado.")
        if cur["y_cm"] + cur["length_cm"] > space.length_cm:
            errors["l"] = _("Se sale del espacio por abajo.")
    return cur, errors


@login_required
@require_POST
def zone_create_view(request, pk):
    space = _space(request, pk)
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    if space.zones.count() >= ZONE_LIMIT:
        return _bad(_("Llegaste al máximo de partes para un espacio."))
    vals, errors = _zone_fields(space, data)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    z = GroundZone.objects.create(space=space, **vals)
    return JsonResponse(_refresh(space, {"zone": zone_dict(z)}), status=201)


@login_required
@require_http_methods(["PATCH", "DELETE"])
def zone_view(request, pk, zid):
    space = _space(request, pk)
    z = get_object_or_404(space.zones, pk=zid)
    if request.method == "DELETE":
        z.delete()
        return JsonResponse(_refresh(space))
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))
    vals, errors = _zone_fields(space, data, z=z)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    for k, v in vals.items():
        setattr(z, k, v)
    z.save()
    return JsonResponse(_refresh(space, {"zone": zone_dict(z)}))


# --- harvest log -------------------------------------------------------


def _harvests(space, pid):
    """Scoped lookup: placement must live inside the user's space."""
    return get_object_or_404(space.placements.select_related("plant"), pk=pid)


@login_required
@require_POST
def harvest_create_view(request, pk, pid):
    """'Registrar cosecha' on the plant sheet. Harvest spaces only — a
    garden placement has nothing harvestable to log."""
    space = _space(request, pk)
    pl = _harvests(space, pid)
    if space.kind != Space.Kind.HARVEST:
        return _bad(_("Las cosechas se registran en espacios de cosecha."))
    data = _json(request)
    if data is None:
        return _bad(_("JSON inválido."))

    values, errors = clean_harvest(data)
    if errors:
        return JsonResponse({"error": _("Revisá los campos."), "fields": errors}, status=400)
    entry = HarvestEntry.objects.create(placement=pl, **values)
    return JsonResponse(
        {"ok": True, "entry": harvest_dict(entry), "harvests": sheet_payload(pl)["harvests"]},
        status=201,
    )


@login_required
@require_http_methods(["DELETE"])
def harvest_delete_view(request, pk, pid, hid):
    space = _space(request, pk)
    pl = _harvests(space, pid)
    entry = get_object_or_404(pl.harvests, pk=hid)
    entry.delete()
    return JsonResponse({"ok": True, "harvests": sheet_payload(pl)["harvests"]})


@login_required
@require_GET
def roots_view(request, pk):
    return JsonResponse(roots_payload(_space(request, pk)))
