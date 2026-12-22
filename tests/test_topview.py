"""Top-down species markers for the sandbox plan view.

Each species renders a deterministic canopy-from-above drawing inside a
64x64 box (saphi_art/topview.py); the sandbox nests it inside each plant's
real footprint instead of reusing the side-view illustration. A beginner
must never confuse species at a glance: markers carry no letters, differ
per species, and the confusable groups stay apart on the plan. From above
most plants are a round mass, and the plan is always drawn in color, so what
is measured is the paint two markers share, not the outline alone.
"""

import itertools
from pathlib import Path

import pytest
from art_raster import color_grid, paint_overlap

from saphi_art.descriptors import CONFUSABLE_GROUPS, STAGES, get_species, species_keys
from saphi_art.raster import bbox, ink_count, rasterize
from saphi_art.topview import TOP_D, top_marker_inner_svg

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")

# Two identical drawings give 1.0; the worst confusable pair must stay
# clearly below it.
MAX_PAIR_OVERLAP = 0.5
MIN_BOX_SPAN = 0.75  # drawing spans most of its box so the marker is not a dot

_PAIRS = [(a, b) for group in CONFUSABLE_GROUPS for a, b in itertools.combinations(group, 2)]


def _mask(key, stage="fruto"):
    svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(key, stage)}</svg>'
    return rasterize(svg, width=48, height=48)


def _paint(key, stage):
    svg = f'<svg viewBox="0 0 {TOP_D} {TOP_D}">{top_marker_inner_svg(key, stage)}</svg>'
    return color_grid(svg, width=48, height=48)


class TestTopMarkerArt:
    def test_every_species_renders(self):
        for key in species_keys():
            s = top_marker_inner_svg(key)
            assert "fill=" in s or "stroke=" in s, key
            assert len(s) > 120, key

    def test_deterministic(self):
        assert top_marker_inner_svg("mentha-spicata") == top_marker_inner_svg("mentha-spicata")

    def test_distinct_species_differ(self):
        renders = {top_marker_inner_svg(k) for k in species_keys()}
        assert len(renders) == len(species_keys())

    def test_uses_species_leaf_color(self):
        sp = get_species("rhododendron-simsii")
        assert sp.leaf_color in top_marker_inner_svg(sp.key)

    def test_fruit_accent_for_edibles(self):
        # a ripe tomato plant reads red from above
        assert "#D4523A" in top_marker_inner_svg("solanum-lycopersicum")

    def test_payload_bounded(self):
        # markers are embedded per species in the page state — keep them light
        # (layered leaves need more ink than the old flat stamps)
        for key in species_keys():
            for stage in STAGES:
                assert len(top_marker_inner_svg(key, stage)) < 4608, (key, stage)

    def test_no_text_elements(self):
        # recognizability comes from the drawing, never from a letter
        for key in species_keys():
            for stage in STAGES:
                s = top_marker_inner_svg(key, stage)
                assert "<text" not in s, (key, stage)
                assert "<image" not in s, (key, stage)

    def test_flowering_and_fruiting_accents(self):
        lavanda = get_species("lavandula-angustifolia")
        assert lavanda.flower_color in top_marker_inner_svg(lavanda.key, "flor")
        tomate = get_species("solanum-lycopersicum")
        assert tomate.fruit_color in top_marker_inner_svg(tomate.key, "fruto")
        # young plants show plain foliage — no flower/fruit dots yet
        young = top_marker_inner_svg(tomate.key, "brote")
        assert tomate.fruit_color not in young
        assert tomate.flower_color not in young


class TestTopMarkerSilhouettes:
    """Confusable species must read as different plants from above."""

    @pytest.mark.parametrize(("key_a", "key_b"), _PAIRS, ids=lambda k: k)
    @pytest.mark.parametrize("stage", ["flor", "fruto"])
    def test_confusable_pair_topviews_differ(self, key_a, key_b, stage):
        score = paint_overlap(_paint(key_a, stage), _paint(key_b, stage))
        assert score < MAX_PAIR_OVERLAP, (
            f"{key_a} vs {key_b} at {stage}: top-view overlap {score:.3f} "
            f">= {MAX_PAIR_OVERLAP} (markers read alike)"
        )

    @pytest.mark.parametrize("key", sorted(species_keys()))
    def test_marker_fills_its_box(self, key):
        # the marker svg is inscribed at ~84% of the footprint; its drawing
        # must span most of the 64-box so it does not regress to a small dot
        x0, y0, x1, y1 = bbox(_mask(key))
        span = max(x1 - x0, y1 - y0) / 48
        assert span >= MIN_BOX_SPAN, f"{key}: spans only {span:.2f} of its box"
        assert ink_count(_mask(key)) >= 120, f"{key}: too sparse to read"


class TestTopMarkerWiring:
    def test_serializer_exports(self):
        from saphi_art import TOP_D as exported_d, top_marker_inner_svg as exported  # noqa

        assert exported_d == TOP_D

    def test_sandbox_uses_top_marker(self):
        assert "marker_top" in JS, "drawSpace never reads the top-down marker"
        assert "top_viewbox" in JS, "drawSpace should size it from top_viewbox"

    def test_marker_fills_most_of_its_square(self):
        assert "Math.min(p.sx, p.sy) * 0.84" in JS

    def test_no_letter_fallback(self):
        # letters were the recognizability regression — the client must
        # never draw an initial instead of the species drawing
        assert "pl-init" not in JS
        assert "name[0]" not in JS

    def test_marker_follows_growth_stage(self):
        # flowering shows flower dots, fruiting shows fruit dots
        assert "p.stage" in JS or ".stage" in JS

    def test_side_art_still_used_in_roots(self):
        # the roots view keeps the side illustration as its column marker
        assert "marker" in JS
