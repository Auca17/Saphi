"""JavaScript numeric semantics the port relies on.

The prototype runs on IEEE-754 doubles with JS rules: division by zero yields
±Infinity (or NaN for 0/0), `Math.round` is half-up (floor(x + 0.5), so
round(-2.5) === -2), and `String(n)` prints integers without a decimal part
and Infinity as "Infinity". Reproducing that exactly keeps the issue output
identical even in degenerate cases (e.g. two plants on the same point).
"""

import math


def js_div(a: float, b: float) -> float:
    """IEEE-754 division like JS: x/0 -> ±Infinity, 0/0 -> NaN."""
    if b != 0:
        return a / b
    if a == 0 or math.isnan(a):
        return math.nan
    return math.copysign(math.inf, a) * math.copysign(1.0, b)


def js_round(v: float) -> float:
    """Math.round: half away from zero for positive, toward +inf for .5 cases.

    Returns a float (inf stays inf, nan stays nan) like the JS result.
    """
    if math.isnan(v) or math.isinf(v):
        return v
    return float(math.floor(v + 0.5))


def js_str(n: float) -> str:
    """String(n): "150" for ints, "7.8" for reals, "Infinity"/"NaN" otherwise."""
    if math.isnan(n):
        return "NaN"
    if math.isinf(n):
        return "Infinity" if n > 0 else "-Infinity"
    if n == int(n):
        return str(int(n))
    return repr(n)


def dec(n: float) -> str:
    """Prototype `dec(n)`: String(n) with a comma decimal separator."""
    return js_str(n).replace(".", ",")
