"""demo-v5 rule changes (T3, S5 fixes 1, 4 and 5).

- Crowding no longer suggests shrinking a plant: shrinking only hides the
  warning while the real plant keeps growing.
- A plant drawn smaller than its adult size is flagged ("undersized").
- A row with more plants than fit at the catalog spacing is flagged.
- A tree with parts toxic to people whose canopy covers a crop warns that
  leaves or fruit can fall into the harvest.
- The walnut message says it holds back growth, not that the food turns
  toxic, and warns against walnut-leaf mulch. Fennel is never "toxic".
"""

from saphi_rules import compute_issues

from .factories import placement, space, spec


def kinds(issues):
    return [i.kind for i in issues]


class TestCrowdingCopy:
    def test_never_suggests_shrinking(self):
        s = space(placements=[placement("a", 0, 0), placement("b", 40, 0)])
        (i,) = compute_issues(s)
        assert i.kind == "crowding"
        assert "achic" not in i.message
        assert i.message == (
            "La a y la b se pisan 20 cm cuando crecen del todo. "
            "Separalas un poco más: van a crecer hasta ese tamaño."
        )


def _rosemary(**over):
    return spec("rosemary", name="Romero", gender="m", spread_x_cm=90, spread_y_cm=90, **over)


class TestUndersized:
    def test_drawn_smaller_than_adult_is_flagged(self):
        s = space(placements=[placement("rosemary", 100, 100, sx=60, sy=60, plant=_rosemary())])
        (i,) = compute_issues(s)
        assert i.kind == "undersized"
        assert i.severity == "warn"
        assert i.confidence == "Medido"
        assert i.type_label == "Va a crecer"
        assert i.placement_ids == ("rosemary", "rosemary")
        assert i.message == (
            "Dibujaste el romero más chico de lo que va a crecer: de adulto ocupa "
            "unos 90 × 90 cm. Volvé a su tamaño adulto para ver si le alcanza el lugar."
        )

    def test_feminine_copy(self):
        lav = spec("lavender", spread_x_cm=60, spread_y_cm=60)
        s = space(placements=[placement("lavender", 100, 100, sx=30, sy=60, plant=lav)])
        (i,) = compute_issues(s)
        assert i.message.startswith(
            "Dibujaste la lavanda más chica de lo que va a crecer: de adulta"
        )

    def test_adult_size_or_bigger_is_fine(self):
        s = space(
            placements=[
                placement("rosemary", 100, 100, sx=90, sy=90, plant=_rosemary()),
                placement("rosemary", 300, 300, sx=120, sy=120, plant=_rosemary(), pid_suffix="-2"),
            ]
        )
        assert compute_issues(s) == []

    def test_two_cm_tolerance(self):
        s = space(placements=[placement("rosemary", 100, 100, sx=88, sy=88, plant=_rosemary())])
        assert compute_issues(s) == []

    def test_a_pot_keeps_it_small_on_purpose(self):
        s = space(
            placements=[placement("rosemary", 100, 100, sx=40, sy=40, pot=30, plant=_rosemary())]
        )
        assert compute_issues(s) == []

    def test_unknown_adult_size_is_not_flagged(self):
        # factories' plants carry no adult size (0): nothing to compare
        s = space(placements=[placement("mint", 100, 100, sx=20, sy=20)])
        assert compute_issues(s) == []

    def test_shrinking_no_longer_hides_a_crowding_problem(self):
        """The old copy invited shrinking until the warning went away: the
        crowding warning goes, but the plant now says it will grow."""
        r = _rosemary()
        small = space(
            placements=[
                placement("rosemary", 100, 100, sx=40, sy=40, plant=r),
                placement("rosemary", 150, 100, sx=40, sy=40, plant=r, pid_suffix="-2"),
            ]
        )
        assert kinds(compute_issues(small)) == ["undersized", "undersized"]


def _strawberry(**over):
    kw = {
        "name": "Frutilla",
        "gender": "f",
        "spread_x_cm": 240,
        "spread_y_cm": 40,
        "spacing_cm": 30,
        "default_count": 8,
    }
    kw.update(over)
    return spec("strawberry", **kw)


class TestRowCapacity:
    def test_catalog_row_fits_its_default_count(self):
        s = space(
            placements=[placement("strawberry", 200, 200, sx=240, sy=40, plant=_strawberry())]
        )
        assert compute_issues(s) == []

    def test_more_plants_than_fit_are_flagged(self):
        s = space(
            placements=[
                placement("strawberry", 200, 200, sx=240, sy=40, count=20, plant=_strawberry())
            ]
        )
        (i,) = compute_issues(s)
        assert i.kind == "row_crowded"
        assert i.severity == "warn"
        assert i.type_label == "Fila apretada"
        assert i.message == (
            "Para 20 plantas de frutilla hacen falta unos 600 cm de fila (una cada 30 cm) "
            "y dibujaste 240 cm. Alargá la fila o poné menos plantas."
        )

    def test_a_shorter_row_with_fewer_plants_is_fine(self):
        """Rows are sized by count: 4 strawberries in 120 cm is honest, not
        an undersized plant."""
        s = space(
            placements=[
                placement("strawberry", 200, 200, sx=120, sy=40, count=4, plant=_strawberry())
            ]
        )
        assert compute_issues(s) == []

    def test_row_along_the_other_axis(self):
        s = space(
            placements=[placement("strawberry", 200, 200, sx=40, sy=240, plant=_strawberry())]
        )
        assert compute_issues(s) == []

    def test_narrow_row_is_still_undersized(self):
        s = space(
            placements=[placement("strawberry", 200, 200, sx=240, sy=20, plant=_strawberry())]
        )
        assert kinds(compute_issues(s)) == ["undersized"]

    def test_no_spacing_no_check(self):
        s = space(
            placements=[placement("carrot", 200, 200, sx=70, sy=25, count=40, plant=spec("carrot"))]
        )
        assert compute_issues(s) == []


def _peach(**over):
    kw = {
        "name": "Durazno",
        "gender": "m",
        "lifecycle": "tree",
        "kind": "harvest",
        "toxic_people": True,
    }
    kw.update(over)
    return spec("peach", **kw)


def _lettuce(**over):
    kw = {"name": "Lechuga", "gender": "f", "kind": "harvest"}
    kw.update(over)
    return spec("lettuce", **kw)


class TestToxicOverhang:
    def _space(self, *placements):
        return space(w=1000, length=1000, placements=placements)

    def test_toxic_tree_canopy_over_a_crop_warns(self):
        s = self._space(
            placement("peach", 500, 500, sx=450, sy=450, h=450, plant=_peach()),
            placement("lettuce", 600, 500, sx=30, sy=30, h=25, plant=_lettuce()),
        )
        found = [i for i in compute_issues(s) if i.kind == "toxic_overhang"]
        (i,) = found
        assert i.severity == "warn"
        assert i.confidence == "Documentado"
        assert i.type_label == "Cuidado al cosechar"
        assert i.placement_ids == ("peach", "lettuce")
        assert i.message == (
            "El durazno tiene partes tóxicas y su copa queda sobre la lechuga: hojas o frutos "
            "pueden caer y mezclarse con la cosecha. Revisá bien lo que juntás o corré "
            "la lechuga fuera de la copa."
        )

    def test_masculine_crop_reads_naturally(self):
        s = self._space(
            placement("peach", 500, 500, sx=450, sy=450, h=450, plant=_peach()),
            placement(
                "tomato",
                600,
                500,
                sx=50,
                sy=50,
                h=60,
                plant=spec("tomato", name="Tomate", gender="m", kind="harvest"),
            ),
        )
        (i,) = [i for i in compute_issues(s) if i.kind == "toxic_overhang"]
        assert "a el " not in i.message
        assert i.message.startswith(
            "El durazno tiene partes tóxicas y su copa queda sobre el tomate:"
        )

    def test_crop_outside_the_canopy_is_fine(self):
        s = self._space(
            placement("peach", 300, 500, sx=450, sy=450, h=450, plant=_peach()),
            placement("lettuce", 700, 500, sx=30, sy=30, h=25, plant=_lettuce()),
        )
        assert "toxic_overhang" not in kinds(compute_issues(s))

    def test_safe_tree_does_not_warn(self):
        s = self._space(
            placement("peach", 500, 500, sx=450, sy=450, h=450, plant=_peach(toxic_people=False)),
            placement("lettuce", 600, 500, sx=30, sy=30, h=25, plant=_lettuce()),
        )
        assert "toxic_overhang" not in kinds(compute_issues(s))

    def test_only_over_food_crops(self):
        s = self._space(
            placement("peach", 500, 500, sx=450, sy=450, h=450, plant=_peach()),
            placement("lettuce", 600, 500, sx=30, sy=30, h=25, plant=_lettuce(kind="garden")),
        )
        assert "toxic_overhang" not in kinds(compute_issues(s))

    def test_a_low_toxic_plant_does_not_overhang(self):
        # a toxic shrub at the crop's height has no canopy above it
        s = self._space(
            placement("peach", 500, 500, sx=100, sy=100, h=40, plant=_peach(lifecycle="shrub")),
            placement("lettuce", 540, 500, sx=30, sy=30, h=25, plant=_lettuce()),
        )
        assert "toxic_overhang" not in kinds(compute_issues(s))

    def test_crowding_still_reported_alongside(self):
        # against the trunk: under the canopy alone it would not be crowding
        s = self._space(
            placement("lettuce", 530, 500, sx=30, sy=30, h=25, plant=_lettuce()),
            placement("peach", 500, 500, sx=450, sy=450, h=450, plant=_peach()),
        )
        issues = compute_issues(s)
        assert kinds(issues).count("crowding") == 1
        (i,) = [i for i in issues if i.kind == "toxic_overhang"]
        assert i.placement_ids == ("lettuce", "peach")


def _walnut():
    return spec("walnut", name="Nogal", gender="m", allelopathic=True, allelopathy_radius_cm=950)


class TestWalnutCopy:
    def test_says_growth_not_food_and_no_leaf_mulch(self):
        s = space(
            w=2400,
            length=2400,
            placements=[
                placement("walnut", 1200, 1200, sx=600, sy=600, plant=_walnut()),
                placement("tomato", 1700, 1200, plant=spec("tomato", allelopathy_sensitive=True)),
            ],
        )
        (i,) = compute_issues(s)
        assert i.message == (
            "El nogal suelta por las raíces una sustancia que frena el crecimiento del "
            "tomate (no lo vuelve tóxico para comer). Plantalo a más de 9,5 m del tronco "
            "o en maceta, y no uses hojas de nogal como mantillo."
        )


def test_fennel_is_never_called_toxic():
    s = space(placements=[placement("fennel", 0, 0), placement("tomato", 65, 0)])
    (i,) = compute_issues(s)
    assert i.message.startswith("El hinojo frena el crecimiento")
    assert "tóxic" not in i.message.lower()


class TestUnderCanopy:
    """People plant low things around trees: sharing the ground is fine."""

    def _pair(self, x, *, tree_h=450, low_h=25):
        return compute_issues(
            space(
                w=1000,
                length=1000,
                placements=[
                    placement("tree", 500, 500, sx=450, sy=450, h=tree_h),
                    placement("low", x, 500, sx=40, sy=40, h=low_h),
                ],
            )
        )

    def test_low_plant_under_a_tree_is_not_crowding(self):
        assert "crowding" not in kinds(self._pair(600))

    def test_against_the_trunk_still_is(self):
        assert "crowding" in kinds(self._pair(549))
        assert "crowding" not in kinds(self._pair(550))

    def test_a_plant_over_half_the_height_competes_with_the_tree(self):
        assert "crowding" in kinds(self._pair(600, low_h=226))
        assert "crowding" not in kinds(self._pair(600, low_h=225))

    def test_a_shrub_is_not_a_tree(self):
        assert "crowding" in kinds(self._pair(600, tree_h=249))
