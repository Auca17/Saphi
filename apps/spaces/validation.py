"""Space size rules shared by the create form (views.space_create) and the
Detalles size editor (api.space_view), so both speak the same limits and
the same plain-Spanish messages."""

from django.utils.translation import gettext_lazy as _

SIDE_MIN_CM = 30
SIDE_MAX_CM = 10_000
DEPTH_MIN_CM = 1
DEPTH_MAX_CM = 300

MSG_NAME = _("Poné un nombre para el espacio.")
MSG_NUMBER = _("Escribí un número, por ejemplo 3,5.")
MSG_SIDE = _("Tiene que medir entre 0,3 y 100 m.")
MSG_DEPTH = _("La profundidad va de 1 a 300 cm.")
HINT_SIDE = _("Entre 0,3 y 100 m")
HINT_DEPTH = _("Entre 1 y 300 cm")


def side_cm(raw: str) -> tuple[int | None, str | None]:
    """Parse a side in metres ("3,5" or "3.5") into whole cm."""
    try:
        cm = round(float(str(raw).strip().replace(",", ".")) * 100)
    except ValueError:
        return None, str(MSG_NUMBER)
    if not SIDE_MIN_CM <= cm <= SIDE_MAX_CM:
        return None, str(MSG_SIDE)
    return cm, None


def depth_cm(raw: str) -> tuple[int | None, str | None]:
    """Optional soil depth in whole cm; blank means "no data"."""
    raw = str(raw).strip()
    if not raw:
        return None, None
    if not raw.isdigit():
        return None, str(MSG_NUMBER)
    if not DEPTH_MIN_CM <= int(raw) <= DEPTH_MAX_CM:
        return None, str(MSG_DEPTH)
    return int(raw), None


# the corner an L-shaped plot is missing, as seen on the plan
SHAPE_CORNERS = {
    "tl": _("Arriba a la izquierda"),
    "tr": _("Arriba a la derecha"),
    "bl": _("Abajo a la izquierda"),
    "br": _("Abajo a la derecha"),
}


def corner_cut(corner: str, width: int, length: int) -> dict:
    """The missing quarter of an L: half of each side, on the 10 cm grid.
    The owner drags it to its real size on the plan."""
    w, h = max(10, round(width / 20) * 10), max(10, round(length / 20) * 10)
    return {
        "kind": "out",
        "x_cm": width - w if corner.endswith("r") else 0,
        "y_cm": length - h if corner.startswith("b") else 0,
        "width_cm": w,
        "length_cm": h,
    }


def space_form(post) -> tuple[dict, dict]:
    """Validate the 'Otro espacio' form. Returns (cleaned values, errors),
    errors keyed by the form field name."""
    values, errors = {}, {}
    name = post.get("name", "").strip()[:60]
    if name:
        values["name"] = name
    else:
        errors["name"] = str(MSG_NAME)
    for field, key in (("w_m", "width_cm"), ("l_m", "length_cm")):
        v, err = side_cm(post.get(field, ""))
        if err:
            errors[field] = err
        else:
            values[key] = v
    v, err = depth_cm(post.get("depth_cm", ""))
    if err:
        errors["depth_cm"] = err
    else:
        values["depth_cm"] = v
    orientation = post.get("orientation")
    values["orientation_deg"] = int(orientation) if orientation and orientation.isdigit() else 0
    return values, errors
