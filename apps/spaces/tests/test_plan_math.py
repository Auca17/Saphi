"""Pure layout helpers of static/js/sandbox.js (S2 axis step, S2 minimum
marker size, S4 roots strokes, tag placement and species grouping), run for real under node.

sandbox.js is a browser module with top-level DOM code, so the test
slices the marked "pure layout helpers" block out of it and evaluates
just that block. Skipped when node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from apps.spaces.rows import plant_row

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


class TestPlantRow:
    CASES = [(43, 15, 14, 6), (43, 8, 10, 11), (100, 100, 16, 5), (30, 30, None, 9), (20, 90, 4, 5)]

    def test_same_layout_in_the_browser_and_on_the_server(self):
        """The plan (JS) and its previews (Python) place a row alike."""
        for sx, sy, n, least in self.CASES:
            js = run(f"plantRow({sx}, {sy}, {json.dumps(n)}, {least})")
            cell, spots = plant_row(sx, sy, n, least)
            assert js["cell"] == pytest.approx(cell)
            assert [tuple(s) for s in js["spots"]] == [pytest.approx(s) for s in spots]

    def test_drawings_stay_inside_and_apart(self):
        for sx, sy, n, least in self.CASES:
            cell, spots = plant_row(sx, sy, n, least)
            assert 1 <= len(spots) <= (n or 1)
            for x, y in spots:
                assert abs(x) + cell / 2 <= sx / 2 + 1e-6 and abs(y) + cell / 2 <= sy / 2 + 1e-6
            assert len(set(spots)) == len(spots)

    def test_a_single_plant_fills_its_box(self):
        assert plant_row(60, 40, None, 5) == (40, [(0, 0)])


class TestMarkerRadius:
    def test_tiny_plants_render_at_a_visible_minimum(self):
        # a 30 cm lettuce in a 50 m plan is 2.4 px wide; it must show >= 9 px radius
        r = run("markerRadius(30, 0.08)")
        assert r * 0.08 == pytest.approx(9)

    def test_real_size_wins_when_it_is_visible(self):
        assert run("markerRadius(120, 0.5)") == 60


class TestDepthStep:
    def test_depth_ticks_are_round_and_readable(self):
        # 120 cm of soil drawn in ~360 px -> 3 px/cm: a tick every 10 cm
        assert run("depthStep(3, 22)") == 10
        # a deep tree root (6 m) in the same height: every half metre
        assert run("depthStep(0.6, 22)") == 50
        assert all(s * k >= 22 for s, k in run("[0.3, 1, 2, 5].map((k) => [depthStep(k, 22), k])"))


POINTS = (
    r"const pts = (svg) => [...svg.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)]"
    ".map((m) => [+m[1], +m[2]]);"
)


def strokes(kind: str, expr: str):
    """rootStrokes(kind, x=100, gy=0, depthPx=120, halfSpreadPx=40, color, seed=7)."""
    return run(
        f"(() => {{ {POINTS} const s = rootStrokes('{kind}', 100, 0, 120, 40, '#3a7', 7);"
        f" const p = pts(s); return {expr}; }})()"
    )


class TestRootStrokes:
    """S4: roots are drawn as tapered strokes per root type, to real depth."""

    def test_every_root_type_reaches_its_depth_and_no_deeper(self):
        for kind in ("pivotante", "fasciculada", "rizoma", "bulbo", "tuberosa", ""):
            deepest = strokes(kind, "Math.max(...p.map((q) => q[1]))")
            assert 108 <= deepest <= 121, (kind, deepest)

    def test_strokes_taper(self):
        widths = strokes(
            "pivotante",
            "[...s.matchAll(/stroke-width=.([0-9.]+)./g)].map((m) => +m[1])",
        )
        assert max(widths) >= 3 * min(widths)

    def test_taproot_has_one_dominant_root_down_the_middle(self):
        mid = strokes("pivotante", "p.filter((q) => q[1] > 100).map((q) => q[0])")
        assert mid and all(abs(x - 100) < 20 for x in mid)

    def test_rhizome_runs_sideways_as_thin_runners(self):
        span = strokes(
            "rizoma",
            "(() => { const r = p.filter((q) => q[1] < 20); "
            "return [Math.min(...r.map((q) => q[0])), Math.max(...r.map((q) => q[0]))]; })()",
        )
        assert span[0] <= 70 and span[1] >= 130
        thick = strokes(
            "rizoma",
            "Math.max(...[...s.matchAll(/stroke-width=.([0-9.]+)./g)].map((m) => +m[1]))",
        )
        assert thick <= 2.5

    def test_deterministic_per_seed(self):
        a = run("rootStrokes('fasciculada', 50, 10, 80, 30, '#000', 3)")
        b = run("rootStrokes('fasciculada', 50, 10, 80, 30, '#000', 3)")
        c = run("rootStrokes('fasciculada', 50, 10, 80, 30, '#000', 4)")
        assert a == b and a != c


class TestPlaceTag:
    BOUNDS = {"x0": 0, "x1": 300, "y0": 0, "y1": 300}

    def place(self, tips):
        return run(
            f"(() => {{ const placed = []; return {json.dumps(tips)}.map(([x, y, w]) => "
            f"placeTag(x, y, w, 16, placed, {json.dumps(self.BOUNDS)})); }})()"
        )

    def test_a_lone_tag_sits_right_beside_its_tip(self):
        (b,) = self.place([[100, 100, 80]])
        assert b["x"] == pytest.approx(108) and b["dy"] == 0

    def test_crowded_tags_never_overlap_and_stay_inside(self):
        boxes = self.place([[100 + i * 6, 100, 90] for i in range(6)])
        for i, a in enumerate(boxes):
            assert 0 <= a["x"] and a["x"] + 90 <= 300 and 0 <= a["y"] and a["y"] + 16 <= 300
            for b in boxes[i + 1 :]:
                assert (
                    a["x"] + 90 <= b["x"]
                    or b["x"] + 90 <= a["x"]
                    or a["y"] + 16 <= b["y"]
                    or b["y"] + 16 <= a["y"]
                )

    def test_tip_near_the_right_edge_flips_left(self):
        (b,) = self.place([[280, 100, 80]])
        assert b["x"] + 80 <= 272


class TestGroupRoots:
    def test_same_species_folds_into_one_row_with_a_count(self):
        items = [
            {"uid": 1, "pid": "lavanda", "name": "Lavanda", "pot": None},
            {"uid": 2, "pid": "romero", "name": "Romero", "pot": None},
            {"uid": 3, "pid": "lavanda", "name": "Lavanda", "pot": 30},
        ]
        rows = run(f"groupRoots({json.dumps(items)})")
        assert [(r["name"], r["count"], r["uids"]) for r in rows] == [
            ("Lavanda", 2, [1, 3]),
            ("Romero", 1, [2]),
        ]
        assert rows[0]["pots"] == 1


class TestShadeRect:
    """Hand-drawn shade (S7): drag and resize keep the patch on the bed."""

    S = {"x": 100, "y": 100, "w": 200, "l": 100}

    def rect(self, dx, dy, mode, W=400, L=400, cell=10):
        args = f"{json.dumps(self.S)}, {dx}, {dy}, {json.dumps(mode)}, {W}, {L}, {cell}"
        return run(f"shadeRect({args})")

    def test_move_snaps_to_the_grid(self):
        assert self.rect(13, -27, "move") == {"x": 110, "y": 70, "w": 200, "l": 100}

    def test_move_never_leaves_the_bed(self):
        assert self.rect(900, 900, "move") == {"x": 200, "y": 300, "w": 200, "l": 100}
        assert self.rect(-900, -900, "move") == {"x": 0, "y": 0, "w": 200, "l": 100}

    def test_resize_keeps_the_corner_and_a_minimum_cell(self):
        assert self.rect(-500, -500, "size") == {"x": 100, "y": 100, "w": 10, "l": 10}
        assert self.rect(500, 500, "size") == {"x": 100, "y": 100, "w": 300, "l": 300}
        assert self.rect(-500, 0, "size", cell=5)["w"] == 10  # server floor: 10 cm


class TestSunGeometryParity:
    """S7b: the client animates the shade with the same solar geometry the
    server judges it with (saphi_rules/sun.py). Pinned point by point."""

    CASES = [
        (lat, doy, h)
        for lat in (-32.89, -45.0, 40.4)
        for doy in (80, 172, 355)
        for h in (7.25, 9.5, 12.0, 13.75, 16.0, 18.5)
    ]

    def test_solar_position_matches_python(self):
        from saphi_rules import solar_position

        got = run(f"{json.dumps(self.CASES)}.map(([a, d, h]) => solarPosition(a, d, h))")
        for (lat, doy, h), js in zip(self.CASES, got, strict=True):
            elev, az = solar_position(lat, doy, h)
            assert js["elev"] == pytest.approx(elev, abs=1e-9)
            assert js["az"] == pytest.approx(az, abs=1e-9)

    def test_shadow_vector_matches_python(self):
        from saphi_rules import shadow_vector

        cases = [
            (250, 33.7, 0, 0),
            (600, 18.5, 106.5, 0),
            (300, 55.8, 276.3, 135),
            (100, 80, 180, 90),
        ]
        got = run(f"{json.dumps(cases)}.map(([h, e, a, o]) => shadowVector(h, e, a, o))")
        for c, js in zip(cases, got, strict=True):
            assert js == pytest.approx(list(shadow_vector(*c)), abs=1e-9)

    def test_in_shadow_matches_python_on_a_grid(self):
        from saphi_rules import Obstacle, in_shadow

        shapes = [
            ("wall", -100, 200, 600, 20),
            ("roof", 100, 100, 200, 150),
            ("tree", 250, -150, 300, 300),
        ]
        vectors = [(0, 374), (-357, 468), (180, -60), (12, 30), (0, 0)]
        points = [(x, y) for x in range(-50, 451, 50) for y in range(-50, 551, 50)]
        cases = [(s, v, p) for s in shapes for v in vectors for p in points]
        # nested loops on the JS side keep the node command line short
        got = run(
            f"(() => {{ const out = [];"
            f" for (const [k, x, y, w, l] of {json.dumps(shapes)})"
            f" for (const [dx, dy] of {json.dumps(vectors)})"
            f" for (const [px, py] of {json.dumps(points)})"
            f" out.push(inShadow({{kind: k, x, y, w, l}}, px, py, dx, dy));"
            f" return out; }})()"
        )
        expected = [
            in_shadow(
                Obstacle(id="o", kind=k, x_cm=x, y_cm=y, width_cm=w, length_cm=ln),
                p[0],
                p[1],
                v[0],
                v[1],
            )
            for (k, x, y, w, ln), v, p in cases
        ]
        assert got == expected
        assert any(expected) and not all(expected)  # the grid sees both sides

    def test_noon_shadow_flips_with_the_hemisphere(self):
        # December noon: Mendoza's shadow points south (down the plan, +y);
        # at 40 N it points north (up the plan, -y)
        south, north = run(
            "[[-32.89, 355], [40.4, 355]].map(([a, d]) => {"
            " const s = solarPosition(a, d, 12); return shadowVector(250, s.elev, s.az, 0); })"
        )
        assert south[1] > 0 and north[1] < 0
        assert abs(south[0]) < 1e-6 and abs(north[0]) < 1e-6

    def test_clock_labels_and_hour_ranges(self):
        assert run("[clockLabel(6.5), clockLabel(13.59), clockLabel(20.65)]") == [
            "6:30",
            "13:35",
            "20:39",
        ]
        assert run("hourRanges([7, 8, 9, 15, 16])") == "de 7 a 10 h y de 15 a 17 h"


class TestShadeRectMargin:
    def test_solid_things_may_stand_off_the_bed(self):
        s = {"x": 0, "y": 0, "w": 400, "l": 20}
        args = f"{json.dumps(s)}, 0, -2000, 'move', 400, 600, 10, 500"
        assert run(f"shadeRect({args})") == {"x": 0, "y": -500, "w": 400, "l": 20}


class TestLabelPlacement:
    """S5: a name takes the first candidate spot that clears every name
    already placed (and the drawings and badges passed in)."""

    def test_boxes_hit_with_room_around(self):
        a = {"x0": 0, "y0": 0, "x1": 10, "y1": 10}
        assert run(f"boxesHit({json.dumps(a)}, {{x0: 10.5, y0: 0, x1: 20, y1: 10}})") is False
        assert run(f"boxesHit({json.dumps(a)}, {{x0: 10.5, y0: 0, x1: 20, y1: 10}}, 1)") is True

    def test_first_free_skips_taken_spots(self):
        cands = [
            {"x0": 0, "y0": 0, "x1": 40, "y1": 12},  # above: taken by a neighbour
            {"x0": 0, "y0": 60, "x1": 40, "y1": 72},  # below: free
        ]
        taken = [{"x0": 20, "y0": 5, "x1": 70, "y1": 17}]
        assert run(f"firstFree({json.dumps(cands)}, {json.dumps(taken)})") == 1

    def test_no_free_spot_returns_minus_one(self):
        cands = [{"x0": 0, "y0": 0, "x1": 40, "y1": 12}]
        taken = [{"x0": -5, "y0": -5, "x1": 50, "y1": 20}]
        assert run(f"firstFree({json.dumps(cands)}, {json.dumps(taken)})") == -1


class TestSizeCap:
    """A plant can be stretched up to the space's edge or its neighbour."""

    LETTUCE = {"uid": 1, "x": 150, "y": 150, "sx": 30, "sy": 30, "h": 25}

    def _cap(self, axis, *others):
        plants = json.dumps([self.LETTUCE, *others])
        return run(
            f"(globalThis.space = {{ w: 400, l: 300, plants: {plants} }}, "
            f"sizeCap(space.plants[0], '{axis}'))"
        )

    def test_alone_it_reaches_the_edges(self):
        assert self._cap("x") == 400
        assert self._cap("y") == 300

    def test_a_neighbour_level_with_it_is_the_new_limit(self):
        basil = {"uid": 2, "x": 300, "y": 150, "sx": 30, "sy": 30, "h": 30}
        assert self._cap("x", basil) == 285
        assert self._cap("y", basil) == 300  # it is beside, not above

    def test_a_neighbour_off_to_a_corner_limits_nothing(self):
        assert self._cap("x", {"uid": 2, "x": 300, "y": 40, "sx": 30, "sy": 30, "h": 30}) == 400

    def test_the_tree_above_it_does_not_limit_it(self):
        tree = {"uid": 2, "x": 250, "y": 150, "sx": 300, "sy": 300, "h": 500}
        assert self._cap("x", tree) == 400

    def test_never_less_than_the_size_it_already_has(self):
        on_top = [
            {"uid": n, "x": x, "y": 150, "sx": 40, "sy": 30, "h": 30}
            for n, x in ((2, 125), (3, 175))
        ]
        assert self._cap("x", *on_top) == 30


class TestPlotShape:
    """The plan and the rules must agree on where the soil is."""

    CUTS = (
        [],
        [(200, 0, 200, 200)],
        [(0, 0, 100, 100), (300, 500, 200, 200)],
        [(100, 0, 200, 200), (200, 100, 200, 200)],
        [(100, 100, 100, 100)],
        [(100, 100, 100, 100), (200, 200, 100, 100)],
        [(0, 0, 400, 600)],
        [(0, 200, 400, 100)],
    )

    def zones(self, cuts, kind="out", rnd=False):
        from saphi_rules import Zone

        return [
            Zone(id=str(i), kind=kind, x_cm=x, y_cm=y, width_cm=w, length_cm=ln, round=rnd)
            for i, (x, y, w, ln) in enumerate(cuts)
        ]

    def test_outline_matches_python(self):
        from saphi_rules import terrain_outline

        cuts = [[dict(zip("xywl", c, strict=True)) for c in cs] for cs in self.CUTS]
        got = run(f"{json.dumps(cuts)}.map((c) => terrainOutline(400, 600, c))")
        want = [terrain_outline(400, 600, self.zones(cs)) for cs in self.CUTS]
        assert got == json.loads(json.dumps(want))

    def test_cover_matches_python(self):
        from dataclasses import replace

        from saphi_rules import zone_at
        from saphi_rules.tests.factories import space

        zones = (
            self.zones([(0, 0, 300, 300)], "deck")
            + self.zones([(50, 50, 200, 200)], "pool", True)
            + self.zones([(100, 100, 60, 60)], "bed")
            + self.zones([(200, 0, 200, 100)])
        )
        s = replace(space(400, 400), zones=tuple(zones))
        js = [
            {
                "kind": z.kind,
                "x": z.x_cm,
                "y": z.y_cm,
                "w": z.width_cm,
                "l": z.length_cm,
                "round": z.round,
            }
            for z in zones
        ]
        pts = [(x, y) for x in range(0, 401, 20) for y in range(0, 401, 20)]
        got = run(
            f"((zs) => {json.dumps(pts)}.map(([x, y]) => zoneAt(zs, x, y)?.kind ?? null))"
            f"({json.dumps(js)})"
        )
        want = [z.kind if (z := zone_at(s, *p)) else None for p in pts]
        assert got == want
        assert set(want) == {None, "deck", "pool", "bed", "out"}
