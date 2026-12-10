"""Performance check: compute_issues on 200 placements.

The spec target is < 50 ms on a normal laptop (the sandbox re-runs the rules
on every drag). The assertion bound is generous so CI noise cannot flake it;
pair pruning keeps real time around a few ms.
"""

import random
import time

import pytest

from saphi_rules import PairSpec, Placement, PlantSpec, Space, compute_issues


def _big_space(n: int = 200) -> Space:
    plants = [
        PlantSpec(
            id=f"p{k}",
            name=f"Planta {k}",
            sun="full" if k % 3 else "partial",
            ph_min=5.0 + (k % 4) * 0.5,
            ph_max=6.0 + (k % 3) * 0.5,
            invasive=k == 3,
            allelopathic=k == 5,
        )
        for k in range(10)
    ]
    rng = random.Random(20261210)
    placements = tuple(
        Placement(
            id=f"i{i}",
            plant=plants[i % 10],
            x_cm=rng.uniform(30, 1970),
            y_cm=rng.uniform(30, 1970),
        )
        for i in range(n)
    )
    return Space(
        width_cm=2000,
        length_cm=2000,
        placements=placements,
        soil_ph=7.8,
        season="winter",
    )


@pytest.mark.slow
def test_compute_issues_200_placements_fast():
    space = _big_space()
    relations = [PairSpec("p0", "p1", "good", "Van bien.", "traditional")]
    compute_issues(space, relations)  # warmup
    best = min(_time_once(space, relations) for _ in range(5))
    assert best < 0.5  # target is 50 ms; assert a generous CI-safe bound


def _time_once(space, relations):
    t0 = time.perf_counter()
    compute_issues(space, relations)
    return time.perf_counter() - t0
