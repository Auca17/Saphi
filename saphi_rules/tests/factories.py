"""Small builders for saphi_rules tests: terse spec/placement/space factories."""

from datetime import date

from saphi_rules import Placement, PlantSpec, Space

_BASE = {
    "mint": {"name": "Menta", "gender": "f", "sun": "partial", "invasive": True},
    "hydrangea": {
        "name": "Hortensia",
        "gender": "f",
        "sun": "partial",
        "ph_min": 5.0,
        "ph_max": 6.5,
    },
    "tomato": {"name": "Tomate", "gender": "m", "sun": "full"},
    "acacia": {"name": "Acacia negra", "gender": "f", "sun": "full", "invasive_ar": True},
    "fennel": {"name": "Hinojo", "gender": "m", "sun": "full", "allelopathic": True},
    "azalea": {"name": "Azalea", "gender": "f", "sun": "partial", "ph_min": 4.5, "ph_max": 6.0},
    "lavender": {"name": "Lavanda", "gender": "f", "sun": "full", "ph_min": 6.5, "ph_max": 8.0},
}


def spec(pid: str = "mint", **over) -> PlantSpec:
    kw = dict(_BASE.get(pid, {"name": pid, "gender": "f", "sun": "full"}))
    kw.update(over)
    return PlantSpec(id=pid, **kw)


def placement(
    pid: str = "mint",
    x: float = 0,
    y: float = 0,
    sx: float = 60,
    sy: float = 60,
    h: float = 50,
    pot: float | None = None,
    count: int | None = None,
    plant: PlantSpec | None = None,
    pid_suffix: str = "",
) -> Placement:
    return Placement(
        id=f"{pid}{pid_suffix}",
        plant=plant or spec(pid),
        x_cm=x,
        y_cm=y,
        spread_x_cm=sx,
        spread_y_cm=sy,
        height_cm=h,
        pot_diameter_cm=pot,
        count=count,
    )


def space(
    w: float = 400,
    length: float = 400,
    placements=(),
    season: str = "today",
    today: date = date(2026, 12, 10),
    latitude: float | None = -32.89,
    hemisphere: str = "south",
    soil_ph: float | None = None,
    orientation_deg: float = 0,
    cell_size_cm: float = 10,
) -> Space:
    return Space(
        width_cm=w,
        length_cm=length,
        placements=tuple(placements),
        season=season,
        today=today,
        latitude=latitude,
        hemisphere=hemisphere,
        soil_ph=soil_ph,
        orientation_deg=orientation_deg,
        cell_size_cm=cell_size_cm,
    )
