"""Audit: which species/stages paint foliage below the soil line.

Run from the repo root with the tests dir on sys.path:

    .venv/Scripts/python.exe scripts/art_audit.py [key ...]

Prints per species/stage the count of foliage-colored cells below SY and
optionally renders a contact sheet (brote..fruto left to right) to PNG.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))

from art_raster import SOIL_Y, color_grid  # noqa: E402
from PIL import Image  # noqa: E402

from saphi_art import STAGES, get_species, plant_svg, species_keys  # noqa: E402

ROOT_SHOULDER = ("root-shoulder", "bulb-shoulder")


def under_cells(key, stage):
    sp = get_species(key)
    grid = color_grid(plant_svg(key, stage))
    colors = {sp.leaf_color.lower(), sp.flower_color.lower()}
    if not (stage == "fruto" and sp.fruit_shape in ROOT_SHOULDER):
        colors.add(sp.fruit_color.lower())
    cells = [
        (x, y)
        for y in range(SOIL_Y + 1, len(grid))
        for x, c in enumerate(grid[y])
        if c and c.lower() in colors
    ]
    return grid, cells


def main():
    keys = sys.argv[1:] or sorted(species_keys())
    for key in keys:
        for stage in STAGES:
            grid, cells = under_cells(key, stage)
            if cells:
                ys = [y for _, y in cells]
                print(
                    f"{key}/{stage}: {len(cells)} cells below soil "
                    f"(max depth {max(ys) - SOIL_Y}, e.g. {cells[:4]})"
                )


def sheet(keys, out, cell_w=120, cell_h=150, scale=2):
    """One row per species, one column per stage."""
    img = Image.new("RGB", (cell_w * len(STAGES), cell_h * len(keys)), "#FFFFFF")
    for r, key in enumerate(keys):
        for c, stage in enumerate(STAGES):
            grid = color_grid(plant_svg(key, stage))
            for y, row in enumerate(grid):
                for x, col in enumerate(row):
                    if col and col.startswith("#") and len(col) == 7:
                        img.putpixel(
                            (c * cell_w + x, r * cell_h + y),
                            tuple(int(col[i : i + 2], 16) for i in (1, 3, 5)),
                        )
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith("--")]
        out = args[0]
        keys = args[1:] or sorted(species_keys())
        sheet(keys, out)
    else:
        main()
