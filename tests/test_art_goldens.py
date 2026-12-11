"""Golden image snapshots for the plant art.

Every species x stage rasterizes to a deterministic 120x150 PNG under
``tests/golden/art/`` — one file per drawing, small enough to review in
git like code.

The comparison is deliberately tolerant: a cell only counts as changed
when its paint differs by more than ``CHANNEL_TOL`` in any RGB channel
(the rasterizer is deterministic, so this is headroom, not slop), and
the test fails only past ``MAX_DIFF_FRACTION`` of the frame — enough
rope for a pixel-level nudge, not for a redrawn leaf. A failure writes
a red-overlay diff next to the goldens under ``tests/golden/diffs/``
and names the path.

After an intentional art change run ``pytest --update-goldens`` and
commit the regenerated PNGs together with the change.
"""

from pathlib import Path

import pytest
from art_raster import BACKGROUND, color_grid, diff_png, to_png
from PIL import Image

from saphi_art import STAGES, plant_svg, species_keys

GOLDEN_DIR = Path(__file__).parent / "golden" / "art"
DIFF_DIR = Path(__file__).parent / "golden" / "diffs"
CHANNEL_TOL = 8
MAX_DIFF_FRACTION = 0.005  # ~90 cells of the 120x150 frame


def _pixels(img):
    raw = img.convert("RGB").tobytes()
    return list(zip(raw[0::3], raw[1::3], raw[2::3], strict=True))


def _grid_to_rgb(grid):
    """Current render as flat RGB pixels (None -> background)."""
    bg = tuple(int(BACKGROUND[i : i + 2], 16) for i in (1, 3, 5))
    out = []
    for row in grid:
        for cell in row:
            if cell and cell.startswith("#") and len(cell) == 7:
                out.append(tuple(int(cell[i : i + 2], 16) for i in (1, 3, 5)))
            elif cell:
                out.append((0, 0, 0))
            else:
                out.append(bg)
    return out


def _golden_as_grid(img):
    """Decoded golden back into paint strings for the diff overlay."""
    white = (255, 255, 255)
    w, h = img.size
    px = _pixels(img)

    def cell(x, y):
        r, g, b = px[y * w + x]
        return None if (r, g, b) == white else f"#{r:02X}{g:02X}{b:02X}"

    return [[cell(x, y) for x in range(w)] for y in range(h)]


def _mismatched(golden_px, current_rgb):
    return sum(
        1
        for a, b in zip(golden_px, current_rgb, strict=True)
        if any(abs(ac - bc) > CHANNEL_TOL for ac, bc in zip(a, b, strict=True))
    )


@pytest.mark.parametrize("key", sorted(species_keys()))
@pytest.mark.parametrize("stage", STAGES)
def test_art_golden(request, key, stage):
    path = GOLDEN_DIR / f"{key}_{stage}.png"
    grid = color_grid(plant_svg(key, stage))

    if request.config.getoption("--update-goldens"):
        GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
        to_png(grid, path)
        return

    if not path.exists():
        pytest.fail(f"missing golden {path} — run pytest --update-goldens to create it")

    golden_img = Image.open(path)
    golden_px = _pixels(golden_img)
    changed = _mismatched(golden_px, _grid_to_rgb(grid))
    total = golden_img.size[0] * golden_img.size[1]
    if changed > total * MAX_DIFF_FRACTION:
        DIFF_DIR.mkdir(parents=True, exist_ok=True)
        diff_path = DIFF_DIR / f"{key}_{stage}.diff.png"
        diff_png(grid, _golden_as_grid(golden_img), diff_path)
        pytest.fail(
            f"{key}/{stage}: {changed}/{total} cells differ from golden "
            f"(>{MAX_DIFF_FRACTION:.1%}); diff saved at {diff_path} — "
            f"if the change is intended, run pytest --update-goldens"
        )
