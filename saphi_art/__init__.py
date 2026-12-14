"""Procedural plant illustrations for Saphi.

Pure Python, no Django imports. Renders deterministic, self-contained,
accessible SVG strings for the species in the prototype catalog.

Public API:
    plant_svg(species_key, stage, size=96)
    plant_thumb_svg(species_key, stage="flor", size=80)  (square, cropped)
    growth_strip_svg(species_key)
    root_svg(species_key, stage)
    patio_scene_svg(), scale_grid_svg(), sow_strip_svg()  (landing art)
    get_species(species_key) -> Species
    species_keys() -> tuple[str, ...]
"""

from saphi_art.descriptors import (
    CONFUSABLE_GROUPS,
    SPECIES,
    STAGES,
    Species,
    get_species,
    species_keys,
    stage_label,
)
from saphi_art.render import plant_inner_svg, plant_svg, plant_thumb_svg
from saphi_art.scene import patio_scene_svg, scale_grid_svg, sow_strip_svg
from saphi_art.sheets import growth_strip_svg, root_frag, root_svg
from saphi_art.topview import TOP_D, top_marker_inner_svg, top_marker_parts

__all__ = [
    "CONFUSABLE_GROUPS",
    "SPECIES",
    "STAGES",
    "Species",
    "TOP_D",
    "get_species",
    "growth_strip_svg",
    "patio_scene_svg",
    "plant_inner_svg",
    "plant_svg",
    "plant_thumb_svg",
    "root_frag",
    "root_svg",
    "scale_grid_svg",
    "sow_strip_svg",
    "species_keys",
    "stage_label",
    "top_marker_inner_svg",
    "top_marker_parts",
]
