"""Pure layout helpers of static/js/sandbox.js (S2 axis step, S2 minimum
marker size, S4 roots label stacking), run for real under node.

sandbox.js is a browser module with top-level DOM code, so the test
slices the marked "pure layout helpers" block out of it and evaluates
just that block. Skipped when node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).resolve().parents[3] / "static" / "js" / "sandbox.js"
START = "/* ---------- pure layout helpers"
END = "/* ---------- end pure layout helpers ---------- */"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node not installed")


def run(expr: str):
    src = JS.read_text(encoding="utf-8")
    block = src[src.index(START) : src.index(END)]
    code = f"{block}\nprocess.stdout.write(JSON.stringify({expr}));"
    out = subprocess.run([NODE, "-e", code], capture_output=True, text=True, check=True, timeout=30)
    return json.loads(out.stdout)


class TestRulerStep:
    def test_20_by_50_m_labels_every_5_m_on_a_phone(self):
        # Patio trasero at 375 px: 50 m drawn in ~400 px -> 0.08 px/cm
        assert run("rulerStep(0.08, 18)") == 500

    def test_small_spaces_keep_one_label_per_metre(self):
        assert run("rulerStep(0.5, 18)") == 100

    def test_steps_are_round_metres(self):
        steps = run("[0.001, 0.004, 0.01, 0.02, 0.05, 0.3].map((k) => rulerStep(k, 18))")
        assert all(s in (100, 200, 500, 1000, 2000, 5000, 10000) for s in steps)
        assert steps == sorted(steps, reverse=True)

    def test_labels_never_closer_than_the_gap(self):
        gaps = run(
            "[0.01, 0.02, 0.03, 0.08, 0.15, 0.4, 1.2]"  # 100 m in >= 100 px
            ".flatMap((k) => [18, 44].map((g) => [rulerStep(k, g) * k, g]))"
        )
        assert all(px >= gap for px, gap in gaps)


class TestMarkerRadius:
    def test_tiny_plants_render_at_a_visible_minimum(self):
        # a 30 cm lettuce in a 50 m plan is 2.4 px wide; it must show >= 9 px radius
        r = run("markerRadius(30, 0.08)")
        assert r * 0.08 == pytest.approx(9)

    def test_real_size_wins_when_it_is_visible(self):
        assert run("markerRadius(120, 0.5)") == 60


class TestStackLabels:
    def test_labels_sharing_a_row_never_overlap(self):
        boxes = [{"cx": x, "w": 60} for x in (10, 30, 50, 70, 200, 215)]
        rows = run(f"stackLabels({json.dumps(boxes)}, 3, 4)")
        placed = [(b, r) for b, r in zip(boxes, rows, strict=True) if r >= 0]
        for i, (a, ra) in enumerate(placed):
            for b, rb in placed[i + 1 :]:
                if ra == rb:
                    assert abs(a["cx"] - b["cx"]) >= (a["w"] + b["w"]) / 2 + 4

    def test_lone_labels_stay_on_the_first_row(self):
        rows = run('stackLabels([{"cx": 10, "w": 40}, {"cx": 200, "w": 40}], 3, 4)')
        assert rows == [0, 0]

    def test_overflow_is_reported_not_stacked_forever(self):
        boxes = [{"cx": 50, "w": 80}] * 5
        assert run(f"stackLabels({json.dumps(boxes)}, 3, 4)") == [0, 1, 2, -1, -1]


class TestDepthStep:
    def test_depth_ticks_are_round_and_readable(self):
        # 120 cm of soil drawn in ~360 px -> 3 px/cm: a tick every 10 cm
        assert run("depthStep(3, 22)") == 10
        # a deep tree root (6 m) in the same height: every half metre
        assert run("depthStep(0.6, 22)") == 50
        assert all(s * k >= 22 for s, k in run("[0.3, 1, 2, 5].map((k) => [depthStep(k, 22), k])"))
