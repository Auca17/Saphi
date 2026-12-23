"""Plan renderer: well-formed SVG, species art, label rules."""

import xml.etree.ElementTree as ET

import pytest

from apps.catalog.models import Plant
from apps.share.render import PAGE_PALETTE, POSTAL_PALETTE, plan_svg
from apps.spaces.models import Placement
from saphi_art.icon import plant_icon

pytestmark = pytest.mark.django_db


@pytest.fixture
def planted(space):
    for slug, x, y in (
        ("lavanda", 100, 120),
        ("romero", 260, 300),
        ("hortensia", 320, 500),
    ):
        Placement.objects.create(space=space, plant=Plant.objects.get(slug=slug), x_cm=x, y_cm=y)
    return space


def _svg(space, palette=PAGE_PALETTE, **kw):
    return plan_svg(space, list(space.placements.select_related("plant")), palette=palette, **kw)


class TestPlanSvg:
    def test_well_formed(self, planted):
        ET.fromstring(_svg(planted))

    def test_species_art_and_names(self, planted):
        svg = _svg(planted)
        assert "Lavanda" in svg and "Romero" in svg
        assert "viewBox" in svg
        # each plant is its icon on the plan, a nested <svg>
        for pl in planted.placements.select_related("plant"):
            assert f'viewBox="{plant_icon(pl.plant.art_key)[0]}"' in svg

    def test_count_suffix(self, space):
        Placement.objects.create(
            space=space,
            plant=Plant.objects.get(slug="lechuga"),
            x_cm=100,
            y_cm=100,
            count=4,
        )
        svg = _svg(space)
        assert "Lechuga ×4" in svg

    def test_a_row_repeats_its_drawing(self, space):
        carrot = Plant.objects.get(slug="zanahoria")
        pl = Placement.objects.create(
            space=space, plant=carrot, x_cm=100, y_cm=100, spread_x_cm=100, count=5
        )
        art = f'viewBox="{plant_icon(carrot.art_key)[0]}"'
        assert _svg(space).count(art) == 5
        pl.count = 1
        pl.save()
        assert _svg(space).count(art) == 1

    def test_max_labels_caps_outside_labels(self, planted):
        svg_full = _svg(planted)
        svg_capped = _svg(planted, max_labels=1)
        assert svg_capped.count('class="pl-lbl"') == 1
        assert svg_full.count('class="pl-lbl"') == 3

    def test_page_palette_uses_theme_vars(self, planted):
        svg = _svg(planted)
        assert "var(--bed)" in svg

    def test_postal_palette_is_self_contained(self, planted):
        """The downloadable file: literal colors + font names, no var()."""
        svg = _svg(planted, palette=POSTAL_PALETTE)
        assert "var(--bed)" not in svg
        assert "#F1E9DE" in svg
        assert "Figtree" in svg

    def test_pot_drawn(self, space):
        Placement.objects.create(
            space=space,
            plant=Plant.objects.get(slug="menta"),
            x_cm=200,
            y_cm=200,
            pot_diameter_cm=40,
        )
        svg = _svg(space)
        assert 'stroke="var(--pot)"' in svg

    def test_empty_space_renders(self, space):
        ET.fromstring(_svg(space))
