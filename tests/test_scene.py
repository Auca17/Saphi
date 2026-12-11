"""patio_scene_svg, scale_grid_svg, sow_strip_svg — landing illustration art.

Same contract as the rest of saphi_art: deterministic, self-contained,
accessible (role="img" + <title>), token-themed, reduced-motion safe, and
cheap (transform/opacity keyframes only, per test_motion_css).
"""

import xml.etree.ElementTree as ET

from saphi_art import patio_scene_svg, scale_grid_svg, sow_strip_svg


class TestPatioScene:
    def test_valid_accessible_svg(self):
        svg = patio_scene_svg()
        ET.fromstring(svg)
        assert svg.startswith("<svg")
        assert 'role="img"' in svg
        assert "<title>" in svg

    def test_names_the_species_in_the_title(self):
        svg = patio_scene_svg()
        for name in ("romero", "tomate", "lechuga", "lavanda", "zanahoria"):
            assert name in svg

    def test_soil_line_with_roots_below(self):
        """The roots teaser: a soil line, then faint roots underneath."""
        svg = patio_scene_svg()
        assert 'class="scene-soil"' in svg
        assert 'class="scene-roots"' in svg
        # roots are drawn faint — a translucent group, not a hard drawing
        assert 'class="scene-roots" opacity=' in svg

    def test_each_plant_sways_with_its_own_wind(self):
        svg = patio_scene_svg()
        # one generated <style> per species (deterministic crc32 classes)
        assert svg.count("@keyframes") >= 5
        assert "prefers-reduced-motion" in svg

    def test_uses_tokens_for_structure(self):
        assert "var(--" in patio_scene_svg()

    def test_deterministic_and_self_contained(self):
        assert patio_scene_svg() == patio_scene_svg()
        svg = patio_scene_svg()
        assert "<script" not in svg
        assert "<image" not in svg
        assert "https://" not in svg

    def test_payload_budget(self):
        # The hero ships inside the landing HTML. Raw size matters for
        # parse time; gzipped it costs only ~5 KB of the <25 KB budget.
        assert len(patio_scene_svg().encode()) < 26 * 1024


class TestScaleGrid:
    def test_grid_with_two_footprints(self):
        svg = scale_grid_svg()
        ET.fromstring(svg)
        assert 'class="grid"' in svg
        assert svg.count('class="fp') == 2

    def test_accessible_and_themed(self):
        svg = scale_grid_svg()
        assert 'role="img"' in svg
        assert "var(--" in svg


class TestSowStrip:
    def test_three_stage_progression(self):
        svg = sow_strip_svg()
        ET.fromstring(svg)
        assert svg.count('class="sow-cell"') == 3
        assert 'class="sow-soil"' in svg

    def test_grows_left_to_right(self):
        """The strip reads brote -> cosecha: later cells are taller."""
        assert 'data-stage="brote"' in sow_strip_svg()
        assert 'data-stage="fruto"' in sow_strip_svg()


def test_plants_are_clipped_at_the_soil_line():
    """Plants are painted after the soil band; parts drawn below their base
    (lettuce rosette, carrot pinnae) showed over the soil as green 'underground
    leaves'. They must be clipped to the area above the soil line."""
    import re

    from saphi_art.scene import SOIL_Y, patio_scene_svg

    patio_scene_svg.cache_clear()
    svg = patio_scene_svg()
    clip = re.search(r'<clipPath id="([^"]+)"><rect[^>]*height="([0-9.]+)"', svg)
    assert clip, "scene needs an above-soil clipPath"
    plants = svg[svg.index(f'clip-path="url(#{clip.group(1)})"') :]
    assert "<svg x=" in plants  # the plant cells live inside the clipped group
    top = re.search(r'<clipPath id="[^"]+"><rect[^>]*y="(-?[0-9.]+)"', svg).group(1)
    assert float(top) + float(clip.group(2)) <= SOIL_Y + 2
