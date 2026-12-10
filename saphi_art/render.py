"""SVG rendering public API. Implemented in the next work unit."""

from functools import cache

from saphi_art.descriptors import get_species


@cache
def plant_svg(species_key: str, stage: str, size: int = 96) -> str:
    get_species(species_key)
    return ""


@cache
def growth_strip_svg(species_key: str) -> str:
    get_species(species_key)
    return ""


@cache
def root_svg(species_key: str, stage: str) -> str:
    get_species(species_key)
    return ""
