"""growth_strip_svg and root_svg: labels, root types, stage scaling."""

import re
import xml.etree.ElementTree as ET

import pytest

from saphi_art import STAGES, growth_strip_svg, root_svg, species_keys
from saphi_art.descriptors import ROOT_TYPES

ALL = list(species_keys())


class TestGrowthStrip:
    @pytest.mark.parametrize("key", ALL)
    def test_renders_all_stages_with_spanish_labels(self, key):
        svg = growth_strip_svg(key)
        ET.fromstring(svg)
        for label in ("Brote", "Crecimiento", "Flor"):
            assert f">{label}<" in svg

    def test_edible_final_label_is_cosecha(self):
        assert ">Cosecha<" in growth_strip_svg("solanum-lycopersicum")

    def test_ornamental_final_label_is_madurez(self):
        assert ">Madurez<" in growth_strip_svg("lavandula-angustifolia")

    def test_deterministic_and_self_contained(self):
        assert growth_strip_svg("zea-mays") == growth_strip_svg("zea-mays")
        assert "https://" not in growth_strip_svg("zea-mays")

    def test_cells_reveal_left_to_right(self):
        """Each stage cell fades in on open, staggered left-to-right."""
        svg = growth_strip_svg("zea-mays")
        assert len(re.findall(r'class="strip-cell', svg)) == len(STAGES)
        delays = [float(d) for d in re.findall(r"animation-delay:([\d.]+)ms", svg)]
        assert len(delays) == len(STAGES)
        assert all(a < b for a, b in zip(delays, delays[1:], strict=False))

    def test_current_stage_highlight_grows_in(self):
        """The current-stage pill animates in, transform/opacity only."""
        svg = growth_strip_svg("zea-mays", current="flor")
        assert "strip-on" in svg
        assert "@keyframes" in svg
        assert "prefers-reduced-motion" in svg

    def test_current_stage_gets_a_here_marker_that_slides_in(self):
        """The 'you are here' pointer slides down onto the current stage."""
        svg = growth_strip_svg("solanum-lycopersicum", current="flor")
        assert svg.count('class="strip-here"') == 1
        assert "@keyframes hereIn" in svg
        blocks = re.findall(r"@media \(prefers-reduced-motion[^)]*\)\{([^}]*)\}", svg)
        assert any("strip-here" in b for b in blocks)

    def test_marker_moves_with_the_current_stage(self):
        flor = growth_strip_svg("solanum-lycopersicum", current="flor")
        brote = growth_strip_svg("solanum-lycopersicum", current="brote")
        assert flor != brote
        for stage in STAGES:
            assert 'class="strip-here"' in growth_strip_svg("solanum-lycopersicum", current=stage)

    def test_each_stage_sways_off_beat(self):
        """All four stage plants share the species wind style but get a
        staggered delay so they don't bob in unison."""
        svg = growth_strip_svg("zea-mays")
        delays = [float(d) for d in re.findall(r"\.sc\d \.w\d+\{animation-delay:([-\d.]+)s\}", svg)]
        assert len(delays) == len(STAGES)
        assert len(set(delays)) == len(STAGES)


class TestRoots:
    @pytest.mark.parametrize("key", ALL)
    def test_valid_svg_with_soil_line(self, key):
        svg = root_svg(key, "flor")
        ET.fromstring(svg)
        assert 'role="img"' in svg
        assert "<title>" in svg
        assert 'stroke="var(--soil)"' in svg

    def test_all_five_root_types_exist(self):
        assert set(ROOT_TYPES) == {"taproot", "fibrous", "rhizome", "bulb", "tuberous"}

    def test_root_types_render_differently(self):
        svgs = {
            root_svg(k, "fruto")
            for k in (
                "daucus-carota",
                "zea-mays",
                "mentha-spicata",
                "allium-cepa",
                "agapanthus-praecox",
            )
        }
        assert len(svgs) == 5

    def test_scales_with_depth(self):
        """A deep taproot tree draws a deeper root than a shallow lettuce."""
        tree = root_svg("gleditsia-triacanthos", "flor")
        lettuce = root_svg("lactuca-sativa", "flor")
        assert tree != lettuce

    def test_stage_scales_root_mass(self):
        assert root_svg("daucus-carota", "brote") != root_svg("daucus-carota", "flor")

    def test_deterministic(self):
        assert root_svg("mentha-spicata", "crecimiento") == root_svg(
            "mentha-spicata", "crecimiento"
        )

    @pytest.mark.parametrize("stage", STAGES)
    def test_every_stage(self, stage):
        ET.fromstring(root_svg("erythrina-crista-galli", stage))
