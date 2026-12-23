"""The rule engine — port of the prototype's `computeIssues` and `shade`.

Rules, in emission order (the prototype's exact order, which the fixtures
assert verbatim):

  per placement:  Invasora en Argentina (crit) · Suelo alcalino (warn, only
                  for acid-loving plants in the ground)
  per pair (i<j): Muy juntas (crit, overlap > 2 cm) · Invasora (crit, a
                  runaway species near another, in ground) · Competencia
                  (warn, allelopathy: the plant's own root-chemical
                  reach when known, else the prototype's 30 cm) · pH del
                  suelo (warn, disjoint pH ranges) · Buenos/Malos vecinos (catalog pair relations)
                  · Sombra (warn, tall plant shading a full-sun one)
  ground zones (only when the space has them):
                  Sin tierra (crit, a plant on the pool, the patio...)
  hand-drawn shade (S7, only when the space has obstacles):
                  Poco sol (warn; crit under half the hours it needs)
                  · Sombra que ayuda (good, shade cloth in summer)

A pot keeps roots and soil apart: root-level checks (spread, allelopathy,
soil pH) are skipped when either plant is potted, while crowding, shade and
the invasive-in-Argentina flag still apply — exactly like the prototype.

Spanish copy is built with the prototype's helpers (`the`/`The`/`gx`/`dec`)
so `Issue.message` is character-for-character identical to `computeIssues`.
"""

import math
from collections.abc import Iterable

from saphi_rules._js import dec, js_round, js_str
from saphi_rules.geometry import gap_between_ax, r_at, zone_at
from saphi_rules.sun import (
    hemisphere,
    hour_ranges,
    is_summer,
    season_label,
    shadow_len,
    sun_hours_at,
    sun_needs,
)
from saphi_rules.types import (
    CONF_DOCUMENTED,
    CONF_ESTIMATED,
    CONF_MEASURED,
    CONF_TRADITIONAL,
    PAVED_KINDS,
    SEVERITY_CRIT,
    SEVERITY_GOOD,
    SEVERITY_WARN,
    Issue,
    PairSpec,
    Placement,
    Space,
)


def _art(p: Placement) -> str:
    return "el" if p.plant.gender == "m" else "la"


def _gx(p: Placement) -> str:
    return "o" if p.plant.gender == "m" else "a"


def _the(p: Placement) -> str:
    return f"{_art(p)} {p.plant.name.lower()}"


def _The(p: Placement) -> str:
    return f"{'El' if _art(p) == 'el' else 'La'} {p.plant.name.lower()}"


def _relation_of(a_id: str, b_id: str, relmap: dict) -> PairSpec | None:
    """Prototype `relationOf`: unordered pair lookup, first match wins."""
    return relmap.get((a_id, b_id)) or relmap.get((b_id, a_id))


def compute_issues(space: Space, relations: Iterable[PairSpec] = ()) -> list[Issue]:
    """Port of `computeIssues(space)`. `relations` replaces the prototype's
    global RELATIONS so the engine stays catalog-agnostic."""
    out: list[Issue] = []
    ps = space.placements
    soil = space.soil_ph

    # Resolved values once, so the O(n^2) loop does no property chasing.
    xs = [p.x_cm for p in ps]
    ys = [p.y_cm for p in ps]
    sxs = [p.sx for p in ps]
    sys_ = [p.sy for p in ps]
    hs = [p.h for p in ps]
    potted = [p.potted for p in ps]

    # Single-plant issues: invasive species in Argentina, and acid-loving
    # plants in alkaline ground (a pot substitutes the soil, so it skips).
    for p1 in ps:
        c = p1.plant
        if c.invasive_ar:
            out.append(
                Issue(
                    kind="invasive_ar",
                    severity=SEVERITY_CRIT,
                    placement_ids=(p1.id, p1.id),
                    confidence=CONF_DOCUMENTED,
                    type_label="Invasora en Argentina",
                    message_key="issues.invasive_ar",
                    params={"plant": _The(p1)},
                    message=(
                        f"{_The(p1)} se dispersa sola por semillas y rebrotes, y desplaza "
                        "a las especies nativas. Mejor elegí una alternativa no invasora, "
                        "como un ceibo."
                    ),
                )
            )
        if soil and not p1.potted and c.ph_max < 6.6:
            out.append(
                Issue(
                    kind="alkaline_soil",
                    severity=SEVERITY_WARN,
                    placement_ids=(p1.id, p1.id),
                    confidence=CONF_ESTIMATED,
                    type_label="Suelo alcalino",
                    message_key="issues.alkaline_soil",
                    fix=p1.id,
                    params={
                        "soil_ph": dec(soil),
                        "plant": _the(p1),
                        "ph_min": dec(c.ph_min),
                        "ph_max": dec(c.ph_max),
                        "accusative": f"Ponel{_gx(p1)}",
                    },
                    message=(
                        f"Tu suelo probable es alcalino (pH {dec(soil)}) y {_the(p1)} "
                        f"prefiere pH {dec(c.ph_min)}–{dec(c.ph_max)}. "
                        f"Ponel{_gx(p1)} en maceta con sustrato ácido."
                    ),
                )
            )
        out.extend(_size_issues(p1))

    relmap: dict[tuple[str, str], PairSpec] = {}
    for r in relations:
        relmap.setdefault((r.a_id, r.b_id), r)

    south = hemisphere(space) == "south"
    sun_from_top = south  # southern hemisphere: the noon sun is to the north
    north_x = -math.sin(math.radians(space.orientation_deg))
    north_y = -math.cos(math.radians(space.orientation_deg))
    # Noon shadow points away from the sun: southwards in the southern
    # hemisphere (the top edge faces north at orientation 0).
    d_sh_x = -north_x if sun_from_top else north_x
    d_sh_y = -north_y if sun_from_top else north_y
    side = "sur" if sun_from_top else "norte"

    # Pair pruning: a pair can only produce an issue if the center distance is
    # under a per-plant "reach". Non-shade rules need gap < 80, i.e. a center
    # distance < 80 + the two ellipse radii; shade needs the shaded plant's
    # center inside the shadow cone (distance < shadow length + both radii).
    # reach_i + reach_j is a safe over-estimate, so skipping pairs that are
    # further apart on either axis never changes the output.
    mds = [max(sxs[i], sys_[i]) for i in range(len(ps))]
    lens = [shadow_len(hs[i], space) for i in range(len(ps))]
    # demo-v4: a known allelopathy radius is measured center to center, so
    # it widens that plant's reach (None everywhere -> the prototype's).
    reach = [
        max(80.0, lens[i], ps[i].plant.allelopathy_radius_cm or 0.0) + mds[i]
        for i in range(len(ps))
    ]

    for i in range(len(ps)):
        reach_i = reach[i]
        for j in range(i + 1, len(ps)):
            dx = xs[j] - xs[i]
            dy = ys[j] - ys[i]
            reach_ij = reach_i + reach[j]
            if abs(dx) > reach_ij or abs(dy) > reach_ij:
                continue
            a, b = ps[i], ps[j]
            c_a, c_b = a.plant, b.plant
            gap = gap_between_ax(
                xs[i],
                ys[i],
                sxs[i],
                sys_[i],
                xs[j],
                ys[j],
                sxs[j],
                sys_[j],
            )
            if not math.isfinite(gap):
                # Same center: the prototype divides by zero and printed
                # "se pisan Infinity cm". Report the full mean-radius overlap.
                gap = -((sxs[i] + sys_[i]) / 4 + (sxs[j] + sys_[j]) / 4)
            if gap < -2 and not under_canopy(a, b):
                out.append(
                    Issue(
                        kind="crowding",
                        severity=SEVERITY_CRIT,
                        placement_ids=(a.id, b.id),
                        confidence=CONF_MEASURED,
                        type_label="Muy juntas",
                        message_key="issues.crowding",
                        params={
                            "a": _The(a),
                            "b": _the(b),
                            "overlap_cm": js_str(js_round(-gap)),
                        },
                        message=(
                            f"{_The(a)} y {_the(b)} se pisan {js_str(js_round(-gap))} cm "
                            "cuando crecen del todo. Separalas un poco más: van a crecer "
                            "hasta ese tamaño."
                        ),
                    )
                )
            # A pot keeps roots and soil apart: root-level checks skip.
            roots_apart = potted[i] or potted[j]
            if (c_a.invasive or c_b.invasive) and gap < 60 and c_a.id != c_b.id:
                inv, other = (a, b) if c_a.invasive else (b, a)
                if not inv.potted:
                    out.append(
                        Issue(
                            kind="invasive",
                            severity=SEVERITY_CRIT,
                            placement_ids=(a.id, b.id),
                            confidence=CONF_DOCUMENTED,
                            type_label="Invasora",
                            message_key="issues.invasive",
                            fix=inv.id,
                            params={
                                "invader": _The(inv),
                                "other": _the(other),
                                "accusative": f"Plantal{_gx(inv)}",
                            },
                            message=(
                                f"{_The(inv)} se expande con estolones bajo tierra y puede "
                                f"invadir {_the(other)}. Plantal{_gx(inv)} en maceta o "
                                "detrás de una barrera de raíces."
                            ),
                        )
                    )
            # Species with a known reach use it and warn only sensitive
            # neighbours; the flat 30 cm rule stays for the rest.
            flat_a = c_a.allelopathic and c_a.allelopathy_radius_cm is None
            flat_b = c_b.allelopathic and c_b.allelopathy_radius_cm is None
            if c_a.id != c_b.id and not roots_apart:
                for al, other in ((a, b), (b, a)):
                    radius = al.plant.allelopathy_radius_cm
                    if radius and other.plant.allelopathy_sensitive:
                        if math.hypot(dx, dy) < radius:
                            out.append(_allelopathy_reach(a, b, al, other, radius))
            if (flat_a or flat_b) and gap < 30 and c_a.id != c_b.id and not roots_apart:
                al, other = (a, b) if flat_a else (b, a)
                out.append(
                    Issue(
                        kind="competition",
                        severity=SEVERITY_WARN,
                        placement_ids=(a.id, b.id),
                        confidence=CONF_TRADITIONAL,
                        type_label="Competencia",
                        message_key="issues.competition",
                        fix=al.id,
                        params={"a": _The(al), "b": _the(other)},
                        message=(
                            f"{_The(al)} frena el crecimiento de las plantas cercanas, "
                            f"como {_the(other)}. Dale su propio rincón o una maceta."
                        ),
                    )
                )
            if (
                (c_a.ph_max < c_b.ph_min or c_b.ph_max < c_a.ph_min)
                and gap < 80
                and not roots_apart
            ):
                small = a if a.sx * a.sy <= b.sx * b.sy else b
                out.append(
                    Issue(
                        kind="soil_ph",
                        severity=SEVERITY_WARN,
                        placement_ids=(a.id, b.id),
                        confidence=CONF_DOCUMENTED,
                        type_label="pH del suelo",
                        message_key="issues.soil_ph",
                        fix=small.id,
                        params={
                            "a": _The(a),
                            "a_ph_min": dec(c_a.ph_min),
                            "a_ph_max": dec(c_a.ph_max),
                            "b": _the(b),
                            "b_ph_min": dec(c_b.ph_min),
                            "b_ph_max": dec(c_b.ph_max),
                        },
                        message=(
                            f"{_The(a)} prefiere pH {dec(c_a.ph_min)}–{dec(c_a.ph_max)} y "
                            f"{_the(b)} prefiere {dec(c_b.ph_min)}–{dec(c_b.ph_max)}. "
                            "Necesitan tierras distintas, o una de las dos en maceta con "
                            "su propia mezcla."
                        ),
                    )
                )
            if gap < -2:
                for tree, crop in ((a, b), (b, a)):
                    if _overhangs(tree, crop):
                        out.append(_toxic_overhang(a, b, tree, crop))
            rel = _relation_of(c_a.id, c_b.id, relmap)
            if rel and gap < 60:
                good = rel.kind == "good"
                out.append(
                    Issue(
                        kind="good_neighbors" if good else "bad_neighbors",
                        severity=SEVERITY_GOOD if good else SEVERITY_WARN,
                        placement_ids=(a.id, b.id),
                        confidence=CONF_DOCUMENTED
                        if rel.confidence == "documented"
                        else CONF_TRADITIONAL,
                        type_label="Buenos vecinos" if good else "Malos vecinos",
                        message_key="issues.good_neighbors" if good else "issues.bad_neighbors",
                        params={"a": c_a.name, "b": c_b.name},
                        message=rel.reason,
                    )
                )
            _shade(space, i, j, south, d_sh_x, d_sh_y, side, ps, xs, ys, sxs, sys_, hs, out)
            _shade(space, j, i, south, d_sh_x, d_sh_y, side, ps, xs, ys, sxs, sys_, hs, out)
    if space.zones:
        out.extend(_ground_issues(space))
    if space.obstacles:
        out.extend(_obstacle_issues(space))
    return out


def _hours(v: float) -> str:
    """Hours to the nearest half, Spanish decimals: 5.4 -> "5,5", 4.0 -> "4"."""
    return dec(js_round(v * 2) / 2)


# How to get a plant out from under each kind of shade (gender suffix slot).
_MOVE_OUT = {
    "wall": "Movel{g} fuera de la sombra de la pared, a un lugar con más sol.",
    "tree": "Movel{g} fuera de la sombra del árbol del vecino, a un lugar con más sol.",
    "roof": "Sacal{g} de abajo del techo, a un lugar con más sol.",
    "cloth": "Probá con una malla más liviana (35 %) o movel{g} a un lugar con más sol.",
}
_THE_SHADE = {"wall": "la pared", "roof": "el techo", "tree": "el árbol del vecino"}
_CLOTH_OFF_SEASON = (
    "Fuera del verano la media sombra le quita demasiada luz: sacala hasta que "
    "vuelva el calor o movel{g} a un lugar con más sol."
)


def _obstacle_issues(space: Space) -> list[Issue]:
    """Per plant under hand-drawn shade: too little sun, or a shade cloth
    that helps through the summer heat (a plus in Cuyo, not only a loss)."""
    out: list[Issue] = []
    summer = is_summer(space)
    by_id = {o.id: o for o in space.obstacles}
    for p in space.placements:
        sh = sun_hours_at(space, p.x_cm, p.y_cm)
        if not sh.covered_by:
            continue
        need_min, _ideal = sun_needs(p.plant)
        eff = sh.effective
        over = [by_id[i] for i in sh.covered_by]
        if eff < need_min:
            # the shade that takes the most sun names the fix
            lost = dict(sh.lost_by)
            worst = max(over, key=lambda o: lost.get(o.id, 0))
            if worst.kind == "cloth" and not summer:
                tail = _CLOTH_OFF_SEASON.format(g=_gx(p))
            else:
                tail = _MOVE_OUT.get(worst.kind, _MOVE_OUT["wall"]).format(g=_gx(p))
            # name when a solid thing's shadow sits on it (it moves with the sun)
            when = ""
            if worst.solid:
                hrs = [sh.start + k for k, b in enumerate(sh.blocker) if b == worst.id]
                when = f" {_THE_SHADE[worst.kind].capitalize()} le hace sombra {hour_ranges(hrs)}."
            msg = (
                f"{_The(p)} necesita {_hours(need_min)} h de sol y acá le llegan "
                f"unas {_hours(eff)}.{when} {tail}"
            )
            out.append(
                Issue(
                    kind="low_sun",
                    severity=SEVERITY_CRIT if eff < need_min / 2 else SEVERITY_WARN,
                    placement_ids=(p.id, p.id),
                    confidence=CONF_ESTIMATED,
                    type_label="Poco sol",
                    message_key="issues.low_sun",
                    params={
                        "plant": _The(p),
                        "min_h": _hours(need_min),
                        "effective_h": _hours(eff),
                        "shade_kind": worst.kind,
                    },
                    message=msg,
                )
            )
            continue
        cloth_pcts = [o.blocks_pct for o in over if o.kind == "cloth"]
        if (
            summer
            and sh.under_cloth
            and cloth_pcts
            and (p.plant.sun != "full" or max(cloth_pcts) <= 50)
        ):
            msg = (
                f"{_The(p)} está bajo la media sombra: en verano l{_gx(p)} protege del "
                f"sol más fuerte y le siguen llegando unas {_hours(eff)} h de sol, "
                "le alcanza."
            )
            out.append(
                Issue(
                    kind="shade_helps",
                    severity=SEVERITY_GOOD,
                    placement_ids=(p.id, p.id),
                    confidence=CONF_ESTIMATED,
                    type_label="Sombra que ayuda",
                    message_key="issues.shade_helps",
                    params={"plant": _The(p), "effective_h": _hours(eff)},
                    message=msg,
                )
            )
    return out


_ZONE_NAMES = {"build": "la casa", "pool": "la pileta", "deck": "el patio", "path": "el camino"}


def _ground_issues(space: Space) -> list[Issue]:
    """Plants whose centre is on something that is not soil. A pot may stand
    on a patio or a path."""
    out = []
    for p in space.placements:
        z = zone_at(space, p.x_cm, p.y_cm)
        if z is None or z.plantable or (p.potted and z.kind in PAVED_KINDS):
            continue
        paved = z.kind in PAVED_KINDS
        o = _gx(p)
        if z.kind == "out":
            where = "quedó fuera del terreno"
        else:
            where = f"quedó sobre {_ZONE_NAMES[z.kind]}, donde no hay tierra"
        cure = (
            f"Correl{o} a la tierra o ponel{o} en maceta." if paved else f"Correl{o} a la tierra."
        )
        out.append(
            Issue(
                kind="no_soil",
                severity=SEVERITY_CRIT,
                placement_ids=(p.id, p.id),
                confidence=CONF_MEASURED,
                type_label="Sin tierra",
                message_key="issues.no_soil",
                params={"plant": _The(p), "zone": z.kind},
                message=f"{_The(p)} {where}. {cure}",
                fix=p.id if paved else None,
            )
        )
    return out


def _allelopathy_reach(
    a: Placement, b: Placement, al: Placement, other: Placement, radius: float
) -> Issue:
    """demo-v4: `al` releases root chemicals that hold back `other` within
    `radius` cm of its trunk (walnut juglone on tomatoes). The fix pots the
    sensitive plant, which keeps its roots and soil apart."""
    of_other = f"del {other.plant.name.lower()}" if _art(other) == "el" else f"de {_the(other)}"
    reach_m = dec(js_round(radius / 10) / 10)
    # demo-v5: it holds back growth; it does not make the food toxic.
    not_toxic = f"no l{_gx(other)} vuelve tóxic{_gx(other)} para comer"
    return Issue(
        kind="competition",
        severity=SEVERITY_WARN,
        placement_ids=(a.id, b.id),
        confidence=CONF_DOCUMENTED,
        type_label="Competencia",
        message_key="issues.allelopathy_reach",
        fix=other.id,
        params={
            "a": _The(al),
            "b": of_other,
            "reach_m": reach_m,
            "accusative": f"Plantal{_gx(other)}",
            "mulch": al.plant.name.lower(),
        },
        message=(
            f"{_The(al)} suelta por las raíces una sustancia que frena el crecimiento "
            f"{of_other} ({not_toxic}). Plantal{_gx(other)} a más de {reach_m} m del "
            f"tronco o en maceta, y no uses hojas de {al.plant.name.lower()} como mantillo."
        ),
    )


# A drawn size this far under the adult one is a real shrink, not rounding
# (the same 2 cm slack the crowding rule allows).
_SIZE_SLACK_CM = 2


def _size_issues(p: Placement) -> list[Issue]:
    """demo-v5 (S5 fixes 1 and 4): a plant drawn smaller than it grows, and
    a row holding more plants than fit at the catalog spacing.

    Shrinking a footprint silences the crowding check while the real plant
    keeps growing, so it gets its own warning. A pot keeps a plant small on
    purpose, so potted plants skip it. A row (count > 1 with a known
    spacing) is sized by its count: its long side is checked by capacity
    (count x spacing), only its short side against the adult width.
    """
    c = p.plant
    out: list[Issue] = []
    count = p.eff_count or 1
    row = count > 1 and c.spacing_cm > 0
    if row:
        long_cm, short_cm = max(p.sx, p.sy), min(p.sx, p.sy)
        need = count * c.spacing_cm
        if need > long_cm + _SIZE_SLACK_CM:
            out.append(
                Issue(
                    kind="row_crowded",
                    severity=SEVERITY_WARN,
                    placement_ids=(p.id, p.id),
                    confidence=CONF_MEASURED,
                    type_label="Fila apretada",
                    message_key="issues.row_crowded",
                    params={
                        "count": count,
                        "plant": c.name.lower(),
                        "need_cm": js_str(need),
                        "spacing_cm": js_str(c.spacing_cm),
                        "drawn_cm": js_str(long_cm),
                    },
                    message=(
                        f"Para {count} plantas de {c.name.lower()} hacen falta unos "
                        f"{js_str(need)} cm de fila (una cada {js_str(c.spacing_cm)} cm) "
                        f"y dibujaste {js_str(long_cm)} cm. Alargá la fila o poné menos "
                        "plantas."
                    ),
                )
            )
        short_adult = min(c.spread_x_cm, c.spread_y_cm)
        small = short_adult > 0 and short_cm < short_adult - _SIZE_SLACK_CM
    else:
        small = (c.spread_x_cm > 0 and p.sx < c.spread_x_cm - _SIZE_SLACK_CM) or (
            c.spread_y_cm > 0 and p.sy < c.spread_y_cm - _SIZE_SLACK_CM
        )
    if small and not p.potted:
        g = _gx(p)
        adult = f"{js_str(c.spread_x_cm)} × {js_str(c.spread_y_cm)}"
        out.insert(
            0,
            Issue(
                kind="undersized",
                severity=SEVERITY_WARN,
                placement_ids=(p.id, p.id),
                confidence=CONF_MEASURED,
                type_label="Va a crecer",
                message_key="issues.undersized",
                params={"plant": _the(p), "adult_cm": adult, "gender": g},
                message=(
                    f"Dibujaste {_the(p)} más chic{g} de lo que va a crecer: de adult{g} "
                    f"ocupa unos {adult} cm. Volvé a su tamaño adulto para ver si le "
                    "alcanza el lugar."
                ),
            ),
        )
    return out


# A canopy people garden under: tree height, and room left around the trunk.
CANOPY_MIN_H_CM = 250
TRUNK_CLEAR_CM = 30


def under_canopy(a: Placement, b: Placement) -> bool:
    """One is a tree and the other a low plant growing under its canopy.

    Sharing the ground there is how people plant around trees, so it is not
    crowding, unless the low plant sits against the trunk. The sun the
    canopy takes away is still reported by the shade rules. sandbox.js has
    the same test (`underCanopy`)."""
    tree, low = (a, b) if a.h >= b.h else (b, a)
    if tree.h < CANOPY_MIN_H_CM or tree.h < 2 * low.h:
        return False
    to_trunk = math.hypot(low.x_cm - tree.x_cm, low.y_cm - tree.y_cm)
    return to_trunk - max(low.sx, low.sy) / 2 >= TRUNK_CLEAR_CM


def _overhangs(tree: Placement, crop: Placement) -> bool:
    """A plant with parts toxic to people stands well above a food crop
    whose footprint its canopy covers (the caller checked the overlap)."""
    return (
        tree.plant.toxic_people
        and crop.plant.kind == "harvest"
        and tree.plant.id != crop.plant.id
        and tree.h >= 2 * crop.h
    )


def _toxic_overhang(a: Placement, b: Placement, tree: Placement, crop: Placement) -> Issue:
    """demo-v5 (S4, S5 fix 5): nothing in the catalog poisons a neighbour
    through the soil; the real path is physical, leaves, berries or pits
    falling into the bed and being picked with the harvest."""
    return Issue(
        kind="toxic_overhang",
        severity=SEVERITY_WARN,
        placement_ids=(a.id, b.id),
        confidence=CONF_DOCUMENTED,
        type_label="Cuidado al cosechar",
        message_key="issues.toxic_overhang",
        fix=None,
        params={"tree": _The(tree), "crop": _the(crop)},
        message=(
            f"{_The(tree)} tiene partes tóxicas y su copa queda sobre {_the(crop)}: hojas o "
            "frutos pueden caer y mezclarse con la cosecha. Revisá bien lo que juntás o "
            f"corré {_the(crop)} fuera de la copa."
        ),
    )


def _shade(
    space: Space,
    t_i: int,
    s_i: int,
    south: bool,
    d_x: float,
    d_y: float,
    side: str,
    ps: tuple[Placement, ...],
    xs: list,
    ys: list,
    sxs: list,
    sys_: list,
    hs: list,
    out: list[Issue],
) -> None:
    """Port of `shade(T, S, out)`: T is tall, S might be shaded at solar noon.

    `orientation_deg` generalizes the prototype's fixed "north at top": the
    shadow is projected along the sun-opposite axis. At 0° the math reduces
    exactly to the prototype (ahead = S.y - T.y, lateral = |S.x - T.x|).
    """
    t, s = ps[t_i], ps[s_i]
    if s.plant.sun != "full" or t.h < s.h * 1.5:
        return
    vx, vy = xs[s_i] - xs[t_i], ys[s_i] - ys[t_i]
    ahead = vx * d_x + vy * d_y
    if ahead <= 0:
        return
    p_x, p_y = -d_y, d_x  # axis perpendicular to the shadow
    overlap = abs(vx * p_x + vy * p_y) < (
        r_at(t.sx, t.sy, p_x, p_y) + r_at(s.sx, s.sy, p_x, p_y) / 2
    )
    dist = ahead - r_at(t.sx, t.sy, d_x, d_y) - r_at(s.sx, s.sy, d_x, d_y)
    length = shadow_len(t.h, space)
    if overlap and dist < length:
        out.append(
            Issue(
                kind="shade",
                severity=SEVERITY_WARN,
                placement_ids=(t.id, s.id),
                confidence=CONF_ESTIMATED,
                type_label="Sombra",
                message_key="issues.shade",
                params={
                    "season_label": season_label(space),
                    "tall": _the(t),
                    "tall_height_cm": js_str(t.h),
                    "shadow_cm": js_str(length),
                    "shaded": _the(s),
                    "side": side,
                },
                message=(
                    f"Al mediodía {season_label(space)}, {_the(t)} ({js_str(t.h)} cm) da "
                    f"{js_str(length)} cm de sombra sobre {_the(s)}, que necesita sol "
                    f"pleno. Corré una de las dos: las plantas altas van del lado {side}."
                ),
            )
        )
