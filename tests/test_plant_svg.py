"""plant_svg: deterministic, self-contained, accessible, distinct SVGs."""

import itertools
import re
import xml.etree.ElementTree as ET

import pytest

from saphi_art import STAGES, get_species, plant_svg, species_keys

ALL = list(species_keys())


def svg_body(svg: str) -> str:
    """SVG markup with species-identifying text stripped (drawing only)."""
    svg = re.sub(r"<title>.*?</title>", "", svg)
    return re.sub(r'aria-label="[^"]*"', "", svg)


class TestContract:
    @pytest.mark.parametrize("key", ALL)
    def test_valid_accessible_svg(self, key):
        svg = plant_svg(key, "flor")
        ET.fromstring(svg)  # parses as XML
        assert svg.startswith("<svg")
        assert 'role="img"' in svg
        assert "<title>" in svg
        assert get_species(key).name in svg
        assert "Flor" in svg

    @pytest.mark.parametrize("key", ALL)
    def test_deterministic(self, key):
        assert plant_svg(key, "crecimiento", size=80) == plant_svg(key, "crecimiento", size=80)

    @pytest.mark.parametrize("key", ALL)
    def test_small_payload(self, key):
        # Species whose signature detail needs more ink: allowed up to 6 KB.
        oversize = {
            "cyclamen-persicum",
            "erythrina-crista-galli",
            "euonymus-japonicus",
            "fragaria-x-ananassa",
            "gleditsia-triacanthos",
            "ligustrum-ovalifolium",
            "mandevilla-sanderi",
            "mentha-spicata",
            "ocimum-basilicum",
            "phaseolus-vulgaris",
            "pisum-sativum",  # demo-v4: the bean drawer (phaseolus) with pea colors
            "pyracantha-crenatoserrata",
            "robinia-pseudoacacia",
            "rosa-x-hybrida",
            "salvia-leucantha",
            "salvia-rosmarinus",
            "solanum-lycopersicum",
            # second nursery round: full bushes and two-colour leaves
            "achillea-millefolium",
            "aloe-vera",
            "asparagus-aethiopicus",
            "begonia-x-benariensis",
            "begonia-x-semperflorens-cultorum",
            "buddleja-madagascariensis",
            "chlorophytum-comosum",
            "coleus-scutellarioides",
            "coprosma-repens",
            "cymbidium-sp",
            "dianthus-caryophyllus",
            "dichondra-repens",
            "dimorphotheca-ecklonis",
            "epipremnum-aureum",
            "euphorbia-pulcherrima",
            "euryops-chrysanthemoides",
            "ficus-benjamina",
            "gardenia-jasminoides",
            "gazania-rigens",
            "hebe-speciosa",
            "hedera-helix",
            "hypericum-calycinum",
            "impatiens-hawkeri",
            "ipomoea-batatas",
            "iresine-herbstii",
            "lantana-montevidensis",
            "lobularia-maritima",
            "mimosa-pudica",
            "nerium-oleander",
            "pachira-aquatica",
            "pelargonium-peltatum",
            "petunia-x-hybrida",
            "phyla-nodiflora",
            "picea-pungens",
            "pittosporum-tobira",
            "salvia-greggii",
            "salvia-guaranitica",
            "salvia-splendens",
            "searsia-crenata",
            "symphyotrichum-novi-belgii",
            "tagetes-patula",
            "verbena-bonariensis",
            "xerochrysum-bracteatum",
            "zephyranthes-candida",
            "curio-articulatus",
            "drosanthemum-floribundum",
            "oxalis-triangularis",
            "phedimus-spurius",
            "selaginella-kraussiana",
        }
        limit = 6144 if key in oversize else 4096
        for stage in STAGES:
            assert len(plant_svg(key, stage).encode()) < limit, f"{key}/{stage} too big"

    @pytest.mark.parametrize("key", ALL)
    def test_self_contained(self, key):
        svg = plant_svg(key, "fruto")
        assert "<script" not in svg
        assert "<image" not in svg
        assert "https://" not in svg
        assert svg.count("http://") == 1  # only the SVG xmlns
        assert "url(" not in svg

    def test_size_param_sets_dimensions(self):
        svg = plant_svg("lavandula-angustifolia", "flor", size=48)
        assert 'width="48"' in svg

    def test_unknown_stage_raises(self):
        with pytest.raises(ValueError, match="stage"):
            plant_svg("lavandula-angustifolia", "adulta")

    def test_unknown_species_raises(self):
        with pytest.raises(KeyError):
            plant_svg("planta-inventada", "flor")


class TestStagesDiffer:
    @pytest.mark.parametrize("key", ALL)
    def test_brote_differs_from_crecimiento(self, key):
        assert svg_body(plant_svg(key, "brote")) != svg_body(plant_svg(key, "crecimiento"))

    @pytest.mark.parametrize("key", ALL)
    def test_flor_adds_or_changes_vs_crecimiento(self, key):
        assert svg_body(plant_svg(key, "flor")) != svg_body(plant_svg(key, "crecimiento"))

    @pytest.mark.parametrize("key", ALL)
    def test_final_stage_differs_from_flor(self, key):
        assert svg_body(plant_svg(key, "fruto")) != svg_body(plant_svg(key, "flor"))


class TestWind:
    @pytest.mark.parametrize("key", ALL)
    def test_sway_animation_present(self, key):
        svg = plant_svg(key, "flor")
        assert "@keyframes" in svg
        assert "transform-origin" in svg
        assert "prefers-reduced-motion" in svg
        assert "animation" in svg

    @pytest.mark.parametrize("key", ALL)
    def test_gust_animation_present(self, key):
        """An occasional stronger gust rides on top of the base sway: a
        longer-period keyframe animation on the outer plant group."""
        svg = plant_svg(key, "flor")
        m = re.search(r"\.g\d+\{[^}]*animation:g\d+ ([\d.]+)s", svg)
        assert m, f"{key}: no gust animation"
        assert 8 <= float(m.group(1)) <= 14.5, (
            f"{key}: gust every {m.group(1)}s, outside the ~8-14s band"
        )
        assert '<g class="g' in svg, f"{key}: no gust wrapper group"

    @pytest.mark.parametrize("key", ALL)
    def test_blooms_lag_the_stem(self, key):
        """Secondary motion: flower heads sit in a .v group rotating on the
        sway period but phase-shifted, so they trail the stems."""
        svg = plant_svg(key, "flor")
        assert 'class="v' in svg, f"{key}: no lagging bloom group at flor"
        sway = re.search(r"animation:a\d+ ([\d.]+)s", svg)
        bloom = re.search(r"animation:b\d+ ([\d.]+)s", svg)
        assert sway and bloom
        assert float(sway.group(1)) == float(bloom.group(1)), (
            f"{key}: bloom period {bloom.group(1)}s != sway {sway.group(1)}s"
        )

    @pytest.mark.parametrize("key", ALL)
    def test_reduced_motion_disables_all_wind(self, key):
        svg = plant_svg(key, "flor")
        m = re.search(r"prefers-reduced-motion:reduce\)\{([^}]*)\}", svg)
        assert m
        for cls in (".w", ".v", ".g"):
            assert cls in m.group(1), f"{key}: {cls} survives reduced-motion"

    def test_phases_differ_across_species(self):
        """Plants must not all sway in sync."""
        delays = set()
        for key in ALL:
            m = re.search(r"animation:[^;]*?(-?\d+(?:\.\d+)?)s infinite", plant_svg(key, "flor"))
            assert m, key
            delays.add(float(m.group(1)))
        # the phase has 40 steps, so a growing catalog must share some
        assert len(delays) >= 32


class TestTheming:
    @pytest.mark.parametrize("key", ALL)
    def test_uses_css_tokens(self, key):
        assert "var(--" in plant_svg(key, "flor")


class TestReviewFixes:
    def test_rosemary_flowers_visible_at_64px(self):
        """Review: romero's small pale-blue flowers were unreadable at 64 px —
        they must be drawn big enough and often enough along the stems."""
        sp = get_species("salvia-rosmarinus")
        svg = plant_svg("salvia-rosmarinus", "flor", size=64)
        flower_groups = re.findall(
            r'<g fill="' + sp.flower_color + r'" transform="translate\([^)]*\)scale\(([\d.]+)\)"',
            svg,
        )
        assert len(flower_groups) >= 8, (
            f"romero/flor: {len(flower_groups)} flowers, too sparse to read"
        )
        smallest = min(float(s) for s in flower_groups)
        assert smallest >= 0.7, f"romero/flor: flower scale {smallest}, too small for 64 px"


class TestPairwiseRenderedDifference:
    @pytest.mark.parametrize(("a", "b"), list(itertools.combinations(ALL, 2)), ids=lambda k: k)
    def test_species_render_differently(self, a, b):
        sa = "".join(svg_body(plant_svg(a, s)) for s in STAGES)
        sb = "".join(svg_body(plant_svg(b, s)) for s in STAGES)
        assert sa != sb, f"{a} and {b} render identically"
