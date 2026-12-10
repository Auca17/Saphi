"""The data migration must reproduce the prototype CATALOG and RELATIONS."""

import pytest

from apps.catalog.models import PairRelation, Plant

pytestmark = pytest.mark.django_db

EXPECTED_SCIENTIFIC_NAMES = {
    "Lavandula angustifolia",
    "Salvia rosmarinus",
    "Hydrangea macrophylla",
    "Agapanthus praecox",
    "Salvia leucantha",
    "Mentha spicata",
    "Nassella tenuissima",
    "Rhododendron simsii",
    "Passiflora caerulea",
    "Erythrina crista-galli",
    "Gleditsia triacanthos",
    "Robinia pseudoacacia",
    "Solanum lycopersicum",
    "Ocimum basilicum",
    "Lactuca sativa",
    "Daucus carota subsp. sativus",
    "Allium cepa",
    "Capsicum annuum",
    "Cucurbita pepo",
    "Zea mays",
    "Phaseolus vulgaris",
    "Foeniculum vulgare",
    "Fragaria × ananassa",
}


def plant(sci):
    return Plant.objects.get(scientific_name=sci)


class TestPlantSeed:
    def test_seeds_the_23_prototype_species(self):
        assert Plant.objects.count() == 23
        assert set(Plant.objects.values_list("scientific_name", flat=True)) == (
            EXPECTED_SCIENTIFIC_NAMES
        )

    def test_single_prototype_values_become_min_max(self):
        lavanda = plant("Lavandula angustifolia")
        assert (lavanda.height_cm_min, lavanda.height_cm_max) == (60, 60)
        assert (lavanda.spread_x_cm_min, lavanda.spread_x_cm_max) == (60, 60)
        assert (lavanda.ph_min, lavanda.ph_max) == (6.5, 8.0)

    def test_flags(self):
        assert plant("Mentha spicata").invasive is True
        assert plant("Foeniculum vulgare").allelopathic is True
        assert plant("Gleditsia triacanthos").invasive_ar is True
        assert plant("Robinia pseudoacacia").invasive_ar is True
        for sci in ("Nassella tenuissima", "Passiflora caerulea", "Erythrina crista-galli"):
            assert plant(sci).native is True
        assert plant("Lavandula angustifolia").pollinator is True
        assert plant("Solanum lycopersicum").native is False

    def test_gender_for_spanish_copy(self):
        assert plant("Solanum lycopersicum").g == "m"
        assert plant("Lavandula angustifolia").g == "f"

    def test_sowing_months_and_days_to_harvest(self):
        assert plant("Solanum lycopersicum").sowing_months == [8, 9, 10, 11]
        assert plant("Zea mays").days_to_harvest_min == 80
        assert plant("Lavandula angustifolia").days_to_harvest_min is None
        assert plant("Lavandula angustifolia").sowing_months == []

    def test_traits(self):
        assert "frostTender" in plant("Solanum lycopersicum").traits
        assert "heatBolt" in plant("Lactuca sativa").traits
        assert plant("Lavandula angustifolia").traits == []

    def test_every_species_has_a_root_system(self):
        assert Plant.objects.filter(root_type="").count() == 0
        assert Plant.objects.filter(root_depth_cm_min__isnull=True).count() == 0
        assert Plant.objects.filter(root_spread_cm_min__isnull=True).count() == 0
        for p in Plant.objects.all():
            assert p.root_depth_cm_min <= p.root_depth_cm_max
            assert p.root_spread_cm_min <= p.root_spread_cm_max

    def test_root_types_match_the_species(self):
        assert plant("Daucus carota subsp. sativus").root_type == "pivotante"
        assert plant("Allium cepa").root_type == "bulbo"
        assert plant("Mentha spicata").root_type == "rizoma"

    def test_every_species_documents_its_sources(self):
        assert Plant.objects.filter(sources={}).count() == 0


class TestRelationSeed:
    def test_seeds_the_six_prototype_relations(self):
        assert PairRelation.objects.count() == 6

    @pytest.mark.parametrize(
        ("a", "b", "kind", "confidence"),
        [
            ("Solanum lycopersicum", "Ocimum basilicum", "good", "traditional"),
            ("Daucus carota subsp. sativus", "Allium cepa", "good", "traditional"),
            ("Zea mays", "Phaseolus vulgaris", "good", "documented"),
            ("Solanum lycopersicum", "Zea mays", "bad", "documented"),
            ("Allium cepa", "Phaseolus vulgaris", "bad", "traditional"),
            ("Cucurbita pepo", "Fragaria × ananassa", "bad", "documented"),
        ],
    )
    def test_relation(self, a, b, kind, confidence):
        pair = PairRelation.objects.get(
            plant_a__scientific_name__in=(a, b), plant_b__scientific_name__in=(a, b)
        )
        assert {pair.plant_a.scientific_name, pair.plant_b.scientific_name} == {a, b}
        assert pair.kind == kind
        assert pair.confidence == confidence
        assert pair.reason
