"""Measure the square that hugs every plant drawing, for each stage.

Rasterizing 139 species takes over a second, too long for a cold start, so the
result is kept in saphi_art/boxes.json. Rebuild after changing a drawing
(tests/test_plan_icon.py says when it is stale):

    python scripts/build_boxes.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saphi_art.descriptors import STAGES, species_keys  # noqa: E402
from saphi_art.render import measure_box  # noqa: E402

if __name__ == "__main__":
    boxes = {k: {s: measure_box(k, s) for s in STAGES} for k in sorted(species_keys())}
    lines = ",\n".join(f'"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in boxes.items())
    (ROOT / "saphi_art" / "boxes.json").write_text(
        "{\n" + lines + "\n}\n", encoding="utf-8", newline="\n"
    )
    print(len(boxes), "species")
