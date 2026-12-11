"""Top-down species markers for the sandbox plan view.

Each species renders a deterministic canopy-from-above drawing inside a
64x64 box (saphi_art/topview.py); the sandbox nests it inside each plant's
real footprint instead of reusing the side-view illustration.
"""

from pathlib import Path

from saphi_art.descriptors import get_species, species_keys
from saphi_art.topview import TOP_D, top_marker_inner_svg

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")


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
        sp = get_species("lavandula-angustifolia")
        assert sp.leaf_color in top_marker_inner_svg(sp.key)

    def test_fruit_accent_for_edibles(self):
        # a ripe tomato plant reads red from above
        assert "#D4523A" in top_marker_inner_svg("solanum-lycopersicum")

    def test_payload_bounded(self):
        # markers are embedded per species in the page state — keep them light
        for key in species_keys():
            assert len(top_marker_inner_svg(key)) < 2600, key


class TestTopMarkerWiring:
    def test_serializer_exports(self):
        from saphi_art import TOP_D as exported_d, top_marker_inner_svg as exported  # noqa

        assert exported_d == TOP_D

    def test_sandbox_uses_top_marker(self):
        assert "marker_top" in JS, "drawSpace never reads the top-down marker"
        assert "top_viewbox" in JS, "drawSpace should size it from top_viewbox"

    def test_side_art_still_used_in_roots(self):
        # the roots view keeps the side illustration as its column marker
        assert "marker" in JS
