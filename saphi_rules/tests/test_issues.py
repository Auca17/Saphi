"""Per-rule unit tests for compute_issues: thresholds, pot exemptions,
ordering, copy, and the catalog pair relations."""

from saphi_rules import PairSpec, compute_issues

from .factories import placement, space, spec


def kinds(issues):
    return [i.kind for i in issues]


class TestInvasiveAR:
    def test_always_critical_even_in_pot(self):
        s = space(placements=[placement("acacia", 100, 100, pot=40)])
        (i,) = compute_issues(s)
        assert i.kind == "invasive_ar"
        assert i.severity == "crit"
        assert i.confidence == "Documentado"
        assert i.placement_ids == ("acacia", "acacia")
        assert i.fix is None
        assert i.message.startswith("La acacia negra se dispersa sola")

    def test_not_flagged_without_flag(self):
        s = space(placements=[placement("tomato", 100, 100)])
        assert compute_issues(s) == []


class TestAlkalineSoil:
    def test_acid_lover_in_ground(self):
        s = space(soil_ph=7.8, placements=[placement("hydrangea", 100, 100)])
        (i,) = compute_issues(s)
        assert i.kind == "alkaline_soil"
        assert i.severity == "warn"
        assert i.confidence == "Estimado"
        assert i.fix == "hydrangea"
        assert i.message == (
            "Tu suelo probable es alcalino (pH 7,8) y la hortensia prefiere "
            "pH 5–6,5. Ponela en maceta con sustrato ácido."
        )

    def test_skipped_in_pot(self):
        s = space(soil_ph=7.8, placements=[placement("hydrangea", 100, 100, pot=40)])
        assert compute_issues(s) == []

    def test_skipped_when_soil_unknown(self):
        s = space(soil_ph=None, placements=[placement("hydrangea", 100, 100)])
        assert compute_issues(s) == []

    def test_boundary_ph_max_6_6(self):
        plant = spec("x", name="X", ph_min=5.5, ph_max=6.6)
        s = space(soil_ph=7.8, placements=[placement("x", 100, 100, plant=plant)])
        assert compute_issues(s) == []

    def test_regular_crop_not_flagged(self):
        # tomato: ph_max 7.5 >= 6.6 — most crops tolerate mild alkalinity.
        s = space(soil_ph=7.8, placements=[placement("tomato", 100, 100)])
        assert compute_issues(s) == []


class TestCrowding:
    def test_threshold_is_two_cm_overlap(self):
        # two 60-cm circles: gap = dist - 60. gap = -2 exactly -> no issue.
        far = space(placements=[placement("a", 0, 0), placement("b", 58, 0)])
        near = space(placements=[placement("a", 0, 0), placement("b", 57, 0)])
        assert kinds(compute_issues(far)) == []
        (i,) = compute_issues(near)
        assert i.kind == "crowding"
        assert i.severity == "crit"
        assert i.confidence == "Medido"
        assert " se pisan 3 cm " in i.message

    def test_identical_positions_report_the_full_overlap(self):
        # Deliberate divergence from the prototype, which printed
        # "se pisan Infinity cm" (r_at(0,0) = Infinity): report the mean-radius
        # overlap instead (60x60 + 60x60 at one spot -> 60 cm).
        s = space(placements=[placement("a", 50, 50), placement("b", 50, 50)])
        (i,) = compute_issues(s)
        assert i.kind == "crowding"
        assert "se pisan 60 cm" in i.message

    def test_pots_still_crowd(self):
        # Pots separate roots, not canopies: crowding still applies.
        s = space(
            placements=[placement("a", 0, 0, pot=30), placement("b", 30, 0, pot=30)],
        )
        assert kinds(compute_issues(s)) == ["crowding"]

    def test_count_does_not_matter(self):
        s = space(
            placements=[
                placement("a", 0, 0, count=14),
                placement("b", 30, 0, count=10),
            ],
        )
        assert kinds(compute_issues(s)) == ["crowding"]


class TestInvasiveSpread:
    def test_mint_invades_other_species(self):
        s = space(placements=[placement("mint", 0, 0), placement("tomato", 70, 0)])
        (i,) = compute_issues(s)
        assert i.kind == "invasive"
        assert i.severity == "crit"
        assert i.fix == "mint"
        assert i.message == (
            "La menta se expande con estolones bajo tierra y puede invadir "
            "el tomate. Plantala en maceta o detrás de una barrera de raíces."
        )

    def test_same_species_excluded(self):
        # 62 cm apart: gap = 2 -> no crowding; invasive skips same-species pairs.
        s = space(
            placements=[
                placement("mint", 0, 0),
                placement("mint", 62, 0, pid_suffix="-2"),
            ],
        )
        assert kinds(compute_issues(s)) == []

    def test_beyond_60cm_gap(self):
        s = space(placements=[placement("mint", 0, 0), placement("tomato", 130, 0)])
        assert kinds(compute_issues(s)) == []

    def test_invader_in_pot_is_safe(self):
        s = space(
            placements=[placement("mint", 0, 0, pot=30), placement("tomato", 70, 0)],
        )
        assert compute_issues(s) == []

    def test_neighbor_in_pot_still_flagged(self):
        # Faithful: only the invader's own pot matters to the prototype.
        s = space(
            placements=[placement("mint", 0, 0), placement("tomato", 70, 0, pot=30)],
        )
        assert kinds(compute_issues(s)) == ["invasive"]

    def test_invader_is_the_flagged_one(self):
        # When the invasive plant is B, it is still the one pointed at.
        s = space(placements=[placement("tomato", 0, 0), placement("mint", 70, 0)])
        (i,) = compute_issues(s)
        assert i.fix == "mint"
        assert i.message.startswith("La menta")


class TestAllelopathy:
    def test_fennel_suppresses_neighbors(self):
        s = space(placements=[placement("fennel", 0, 0), placement("tomato", 65, 0)])
        (i,) = compute_issues(s)
        assert i.kind == "competition"
        assert i.confidence == "Tradicional"
        assert i.fix == "fennel"
        assert i.message.startswith("El hinojo frena el crecimiento")

    def test_gap_over_30cm(self):
        s = space(placements=[placement("fennel", 0, 0), placement("tomato", 100, 0)])
        assert kinds(compute_issues(s)) == []

    def test_pot_on_either_side_separates_roots(self):
        for pot_a, pot_b in [(30, None), (None, 30)]:
            s = space(
                placements=[
                    placement("fennel", 0, 0, pot=pot_a),
                    placement("tomato", 65, 0, pot=pot_b),
                ],
            )
            assert compute_issues(s) == []

    def test_same_species_excluded(self):
        # 72 cm apart: gap = 27 -> within 30 but same species -> excluded.
        s = space(
            placements=[
                placement("fennel", 0, 0),
                placement("fennel", 72, 0, pid_suffix="-2"),
            ],
        )
        assert kinds(compute_issues(s)) == []


def _walnut(radius=1000):
    return spec("walnut", name="Nogal", gender="m", allelopathic=True, allelopathy_radius_cm=radius)


def _sensitive(pid="tomato"):
    return spec(pid, allelopathy_sensitive=True)


class TestAllelopathyRadius:
    """demo-v4 (S2): a species with a known root-chemical reach (walnut
    juglone) warns sensitive neighbours anywhere inside that reach, and
    leaves tolerant ones alone."""

    def _space(self, *placements, w=2400):
        return space(w=w, length=w, placements=placements)

    def test_walnut_warns_a_sensitive_tomato_inside_its_reach(self):
        s = self._space(
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut()),
            placement("tomato", 1700, 1200, plant=_sensitive()),
        )
        (i,) = compute_issues(s)
        assert i.kind == "competition"
        assert i.severity == "warn"
        assert i.confidence == "Documentado"
        assert i.placement_ids == ("walnut", "tomato")
        assert i.fix == "tomato"
        assert i.message_key == "issues.allelopathy_reach"
        assert i.message == (
            "El nogal suelta por las raíces una sustancia que frena el crecimiento del "
            "tomate (no lo vuelve tóxico para comer). Plantalo a más de 10 m del tronco "
            "o en maceta, y no uses hojas de nogal como mantillo."
        )

    def test_reach_beyond_the_old_pair_pruning(self):
        """9 m away is far outside the 80 cm pair reach used before: the
        radius must widen the pruning or the pair is never checked."""
        s = self._space(
            placement("tomato", 300, 1200, plant=_sensitive()),
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut()),
        )
        (i,) = compute_issues(s)
        assert i.placement_ids == ("tomato", "walnut")
        assert i.message.startswith("El nogal suelta por las raíces")

    def test_feminine_neighbour_and_decimal_reach(self):
        s = self._space(
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut(750)),
            placement("strawberry", 1600, 1200, plant=_sensitive("strawberry")),
        )
        (i,) = compute_issues(s)
        assert i.message.endswith(
            "frena el crecimiento de la strawberry (no la vuelve tóxica para comer). "
            "Plantala a más de 7,5 m del tronco o en maceta, y no uses hojas de nogal "
            "como mantillo."
        )

    def test_tolerant_neighbour_is_not_warned(self):
        s = self._space(
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut()),
            # 10 cm edge gap: the old flat rule would warn any neighbour here
            placement("carrot", 1530, 1200, sx=40, sy=40),
        )
        assert compute_issues(s) == []

    def test_outside_the_reach_is_fine(self):
        s = self._space(
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut(500)),
            placement("tomato", 1800, 1200, plant=_sensitive()),
        )
        assert compute_issues(s) == []

    def test_potted_neighbour_keeps_its_roots_apart(self):
        s = self._space(
            placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut()),
            placement("tomato", 1700, 1200, pot=40, plant=_sensitive()),
        )
        assert compute_issues(s) == []

    def test_sensitive_plant_next_to_fennel_keeps_the_flat_rule(self):
        """No radius on fennel: the prototype's 30 cm rule, unchanged."""
        s = space(
            placements=[placement("fennel", 0, 0), placement("tomato", 65, 0, plant=_sensitive())]
        )
        (i,) = compute_issues(s)
        assert i.message_key == "issues.competition"
        assert i.message.startswith("El hinojo frena el crecimiento")


class TestSoilPhPair:
    def test_disjoint_ranges_close_by(self):
        # hydrangea 5.0–6.5 vs lavender 6.5–8.0 overlap at 6.5 -> not disjoint.
        s = space(placements=[placement("hydrangea", 0, 0), placement("lavender", 100, 0)])
        assert kinds(compute_issues(s)) == []
        # azalea 4.5–6.0 vs lavender 6.5–8.0 are disjoint -> issue.
        s = space(placements=[placement("azalea", 0, 0), placement("lavender", 100, 0)])
        (i,) = compute_issues(s)
        assert i.kind == "soil_ph"
        assert i.severity == "warn"
        assert i.confidence == "Documentado"
        assert i.message == (
            "La azalea prefiere pH 4,5–6 y la lavanda prefiere 6,5–8. "
            "Necesitan tierras distintas, o una de las dos en maceta con su "
            "propia mezcla."
        )

    def test_fix_points_to_smaller_plant(self):
        # Equal areas tie-break to A; a smaller B is the fix target.
        s = space(
            placements=[
                placement("azalea", 0, 0, sx=90, sy=90),
                placement("lavender", 100, 0, sx=60, sy=60),
            ],
        )
        (i,) = compute_issues(s)
        assert i.fix == "lavender"

    def test_beyond_80cm_gap(self):
        s = space(placements=[placement("hydrangea", 0, 0), placement("lavender", 200, 0)])
        assert kinds(compute_issues(s)) == []

    def test_pot_separates(self):
        s = space(
            placements=[placement("hydrangea", 0, 0, pot=40), placement("lavender", 100, 0)],
        )
        assert compute_issues(s) == []


class TestPairRelations:
    RELS = [PairSpec("a", "b", "good", "Van bien juntas.", "traditional")]

    def test_good_pair_within_60cm(self):
        s = space(placements=[placement("a", 0, 0), placement("b", 80, 0)])
        (i,) = compute_issues(s, self.RELS)
        assert i.kind == "good_neighbors"
        assert i.severity == "good"
        assert i.type_label == "Buenos vecinos"
        assert i.confidence == "Tradicional"
        assert i.message == "Van bien juntas."

    def test_bad_pair(self):
        rels = [PairSpec("a", "b", "bad", "No se llevan.", "documented")]
        s = space(placements=[placement("a", 0, 0), placement("b", 80, 0)])
        (i,) = compute_issues(s, rels)
        assert (i.kind, i.severity, i.type_label, i.confidence) == (
            "bad_neighbors",
            "warn",
            "Malos vecinos",
            "Documentado",
        )

    def test_gap_boundary(self):
        # gap = dist - 60: at gap 60 it stops triggering.
        s = space(placements=[placement("a", 0, 0), placement("b", 120, 0)])
        assert kinds(compute_issues(s, self.RELS)) == []
        s = space(placements=[placement("a", 0, 0), placement("b", 119, 0)])
        assert kinds(compute_issues(s, self.RELS)) == ["good_neighbors"]

    def test_reversed_order_matches(self):
        s = space(placements=[placement("b", 0, 0), placement("a", 80, 0)])
        (i,) = compute_issues(s, self.RELS)
        assert i.placement_ids == ("b", "a")


class TestShade:
    # Mendoza summer noon elevation ≈ 80.5°: a 200 cm plant casts ~33 cm.
    # Winter (~33.7°) -> ~300 cm, which reaches much further south.
    def test_tall_shades_full_sun_to_the_south(self):
        s = space(
            season="summer",
            placements=[placement("tall", 100, 100, h=300), placement("short", 100, 200, h=80)],
        )
        (i,) = compute_issues(s)
        assert i.kind == "shade"
        assert i.placement_ids == ("tall", "short")
        assert i.severity == "warn"
        assert i.confidence == "Estimado"
        assert "en pleno verano" in i.message
        assert i.message.endswith("las plantas altas van del lado sur.")

    def test_partial_sun_plant_not_flagged(self):
        s = space(
            season="summer",
            placements=[
                placement("tall", 100, 100, h=300),
                placement("hydra", 100, 200, h=80, plant=spec("hydra", sun="partial")),
            ],
        )
        assert compute_issues(s) == []

    def test_height_ratio_1_5_required(self):
        # T must be at least 1.5x S: 120 vs 80 qualifies, 119 does not.
        # Winter sun (shadow ~180 cm for 120 cm tall) reaches the 100 cm gap.
        ok = space(
            season="winter",
            placements=[placement("tall", 100, 100, h=120), placement("short", 100, 200, h=80)],
        )
        no = space(
            season="winter",
            placements=[placement("tall", 100, 100, h=119), placement("short", 100, 200, h=80)],
        )
        assert kinds(compute_issues(ok)) == ["shade"]
        assert kinds(compute_issues(no)) == []

    def test_ahead_required(self):
        # In the south the shadow falls +y: S north of T is not shaded.
        s = space(
            season="summer",
            placements=[placement("tall", 100, 200, h=300), placement("short", 100, 100, h=80)],
        )
        assert compute_issues(s) == []

    def test_lateral_overlap_required(self):
        s = space(
            season="summer",
            placements=[
                placement("tall", 100, 100, h=300, sx=40, sy=40),
                placement("short", 300, 200, h=80),
            ],
        )
        assert compute_issues(s) == []

    def test_beyond_shadow_length(self):
        s = space(
            season="summer",
            placements=[placement("tall", 100, 100, h=200), placement("short", 100, 400, h=80)],
        )
        assert compute_issues(s) == []

    def test_northern_hemisphere_direction(self):
        # North of the equator the noon sun is to the south: shadows fall -y.
        s = space(
            season="summer",
            latitude=40.4,
            placements=[placement("tall", 100, 200, h=300), placement("short", 100, 100, h=80)],
        )
        (i,) = compute_issues(s)
        assert i.kind == "shade"
        assert i.message.endswith("las plantas altas van del lado norte.")

    def test_pots_do_not_block_shade(self):
        s = space(
            season="summer",
            placements=[
                placement("tall", 100, 100, h=300, pot=40),
                placement("short", 100, 200, h=80, pot=40),
            ],
        )
        assert kinds(compute_issues(s)) == ["shade"]

    def test_season_label_in_copy(self):
        s = space(
            season="winter",
            placements=[placement("tall", 100, 100, h=300), placement("short", 100, 200, h=80)],
        )
        (i,) = compute_issues(s)
        assert "Al mediodía en pleno invierno," in i.message


class TestOrientation:
    """orientation_deg rotates the shadow axis; 0° = prototype behavior."""

    def test_ninety_degrees_rotates_shadow(self):
        # Top edge faces east (90° clockwise from north): the noon sun in the
        # south still comes from the north, which is now to the LEFT, so the
        # shadow falls +x. S east of T is shaded.
        s = space(
            season="summer",
            orientation_deg=90,
            placements=[placement("tall", 100, 100, h=300), placement("short", 200, 100, h=80)],
        )
        assert kinds(compute_issues(s)) == ["shade"]

    def test_unrelated_direction_not_shaded(self):
        s = space(
            season="summer",
            orientation_deg=90,
            placements=[placement("tall", 100, 100, h=300), placement("short", 100, 200, h=80)],
        )
        assert compute_issues(s) == []


class TestIssueShape:
    def test_fields(self):
        s = space(placements=[placement("a", 0, 0), placement("b", 30, 0)])
        (i,) = compute_issues(s)
        assert i.message_key == "issues.crowding"
        assert i.params["overlap_cm"] == "30"
        assert i.type_label == "Muy juntas"
        assert i.fix is None


def test_plants_on_the_same_spot_never_say_infinity():
    # Two plants at identical coordinates: the center distance is 0 and the
    # prototype's gap maths yields Infinity ("se pisan Infinity cm").
    a = placement("mint", x=100, y=100)
    b = placement("mint", x=100, y=100, pid_suffix="-2")
    issues = compute_issues(space(placements=[a, b]))
    crowd = [i for i in issues if i.kind == "crowding"]
    assert crowd, issues
    for i in crowd:
        assert "Infinity" not in i.message and "NaN" not in i.message
        assert "Infinity" not in str(i.params)
