"""A row of small plants ("Zanahoria ×14") repeats its drawing along its box."""

from math import ceil


def plant_row(sx: float, sy: float, n: int | None, least: float):
    """How wide each drawing gets and where they stand, inside a sx × sy box
    centred on 0,0. When they would fall under ``least``, only as many as
    stay readable are drawn: the label keeps the real number. Mirrored by
    ``plantRow`` in static/js/sandbox.js."""
    m = max(1, min(n or 1, max(1, int(sx // least)) * max(1, int(sy // least))))
    rows = max(range(1, m + 1), key=lambda r: min(sx / ceil(m / r), sy / r))
    cols = ceil(m / rows)
    spots = []
    for i in range(m):
        r = i // cols
        here = min(cols, m - r * cols)  # a short last row stays centred
        spots.append(((i % cols + 0.5) * (sx / here) - sx / 2, (r + 0.5) * (sy / rows) - sy / 2))
    return min(sx / cols, sy / rows), spots
