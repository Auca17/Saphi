"""demo-v5 (T3, S5 fixes 4-6): catalog corrections from the v5 audit,
checked through the migrated database (migration 0009) and the public
catalog pages."""

import pytest

from apps.catalog.models import Plant
from apps.catalog.rules_adapter import all_pair_specs, plant_spec
from apps.catalog.seed_data import PLANTS, plant_kwargs
from apps.catalog.seed_data_ar import PLANTS_AR, plant_kwargs_ar
from apps.catalog.seed_data_v4 import EXTRA, PLANTS_V4, extra_fields, plant_kwargs_v4
from saphi_rules import Placement, Space, compute_issues

pytestmark = pytest.mark.django_db


def plant(slug):
    return Plant.objects.get(slug=slug)


def _seed_values():
    out = {}
    for e in PLANTS:
        out[e["scientific_name"]] = plant_kwargs(e)
    for e in PLANTS_AR:
        out[e["scientific_name"]] = plant_kwargs_ar(e)
    for sci, e in EXTRA.items():
        out[sci].update(extra_fields(e)[0])
    for e in PLANTS_V4:
        out[e["scientific_name"]] = plant_kwargs_v4(e)
    return out


def test_migrated_catalog_matches_the_seed_modules():
    """Migration 0009 freezes its values; the seed modules must say the same
    thing, or a fresh database and an upgraded one would disagree."""
    for sci, kw in _seed_values().items():
        row = Plant.objects.get(scientific_name=sci)
        for field, value in kw.items():
            if field in ("sources", "slug"):
                continue
            got = getattr(row, field)
            if field in ("ph_min", "ph_max"):
                got = float(got)
            assert got == value, (sci, field, got, value)


class TestSizes:
    @pytest.mark.parametrize(
        "slug,size",
        [("chaucha", (20, 20)), ("espinaca", (15, 15)), ("rucula", (12, 12)), ("maiz", (30, 30))],
    )
    def test_single_plants_match_in_row_spacing(self, slug, size):
        p = plant(slug)
        assert (p.spread_x_cm_max, p.spread_y_cm_max) == size

    def test_pea_is_a_row(self):
        p = plant("arveja")
        assert (p.spread_x_cm_max, p.spread_y_cm_max, p.spacing_cm, p.default_count) == (
            100,
            20,
            5,
            20,
        )

    def test_every_row_fits_its_default_count(self):
        rows = Plant.objects.exclude(default_count=None)
        assert rows.count() == 8
        for p in rows:
            long_side = max(p.spread_x_cm_max, p.spread_y_cm_max)
            assert p.default_count * p.spacing_cm <= long_side, p.slug

    def test_default_rows_raise_no_size_warning(self):
        """A row placed at its catalog size and count is honest: no
        undersized or row_crowded issue for any catalog plant."""
        placements = tuple(
            Placement(id=p.slug, plant=plant_spec(p), x_cm=5000, y_cm=5000)
            for p in Plant.objects.all()
        )
        for pl in placements:
            s = Space(width_cm=10000, length_cm=10000, placements=(pl,))
            kinds = [i.kind for i in compute_issues(s)]
            assert "undersized" not in kinds and "row_crowded" not in kinds, pl.id


class TestRoots:
    def test_tomato_is_deep_rooted(self):
        p = plant("tomate")
        assert (p.root_depth_cm_min, p.root_depth_cm_max) == (45, 120)

    def test_squashes_agree(self):
        assert plant("zapallito").root_type == plant("zapallo").root_type == "pivotante"
        assert plant("zapallo").root_depth_cm_max == 150

    def test_beet_and_radish_are_taproots(self):
        assert plant("remolacha").root_type == "pivotante"
        assert plant("rabanito").root_type == "pivotante"

    def test_shallow_wide_trees(self):
        robinia = plant("acacia-blanca")
        assert robinia.root_type == "fasciculada"
        assert (robinia.root_spread_cm_min, robinia.root_spread_cm_max) == (400, 1000)
        for slug in ("platano", "olivo"):
            p = plant(slug)
            assert (p.root_type, p.root_depth_cm_max) == ("fasciculada", 150), slug
        for slug in ("durazno", "damasco", "ciruelo", "membrillo", "granado"):
            p = plant(slug)
            assert (p.root_type, p.root_depth_cm_min, p.root_depth_cm_max) == (
                "fasciculada",
                40,
                120,
            ), slug


class TestToxicity:
    def test_robinia_is_toxic_for_kids_and_pets(self):
        p = plant("acacia-blanca")
        assert p.toxic_people and p.toxic_pets
        assert "semillas" in p.toxicity_note
        assert p.sources["toxicity"].startswith("Confianza alta")

    def test_stone_fruit_kernels(self):
        for slug in ("durazno", "damasco", "ciruelo"):
            p = plant(slug)
            # demo-v5 S8: the fruit is food, so a note and no flag
            assert not p.toxic_people and not p.toxic_pets, slug
            assert "carozo" in p.toxicity_note and "La fruta se come" in p.toxicity_note

    def test_fig_sap_is_a_note_not_a_poison_flag(self):
        p = plant("higuera")
        assert not p.toxic_people and not p.toxic_pets
        assert "savia" in p.toxicity_note

    def test_ceibo_and_fennel_stay_unflagged(self):
        # ceibo: no source could be fetched; fennel is never "toxic"
        for slug in ("ceibo", "hinojo"):
            p = plant(slug)
            assert not p.toxic_people and not p.toxic_pets and not p.toxicity_note, slug

    def test_adapter_passes_toxic_people(self):
        assert plant_spec(plant("acacia-blanca")).toxic_people
        assert not plant_spec(plant("lechuga")).toxic_people

    def test_robinia_over_lettuce_warns_through_the_real_catalog(self):
        peach, lettuce = plant_spec(plant("acacia-blanca")), plant_spec(plant("lechuga"))
        s = Space(
            width_cm=1000,
            length_cm=1000,
            placements=(
                Placement(id="d", plant=peach, x_cm=500, y_cm=500),
                Placement(id="l", plant=lettuce, x_cm=600, y_cm=500),
            ),
        )
        kinds = [i.kind for i in compute_issues(s, all_pair_specs())]
        assert "toxic_overhang" in kinds

    def test_fig_sheet_shows_the_sap_note(self, client):
        html = client.get("/catalogo/higuera/").content.decode()
        assert "Ojo con" in html and "savia" in html
        assert "<b></b>" not in html


class TestTreeGrowth:
    def test_every_tree_knows_its_years_to_adult(self):
        trees = Plant.objects.filter(lifecycle=Plant.Lifecycle.TREE)
        assert trees.count() == 20
        for t in trees:
            assert t.years_to_adult and 3 <= t.years_to_adult <= 20, t.slug
            assert t.sources["growth"].startswith("Aproximado")

    def test_crops_have_none(self):
        assert plant("tomate").years_to_adult is None
