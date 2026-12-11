"""Legible weather icons: alert days in the 5-day strip get a bigger icon
(28-32 px, still tidy at 320 px) and each hazard gets motion you can read
at arm's length — hailstones fall and bounce on a ground line, the Zonda
sweeps wind lines with a leaf tumbling across, frost twinkles while a
frost line grows, and every loop rests so it doesn't nag. Reduced motion
freezes each loop on its natural rest state."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "templates/weather/_wx_icon.html").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/app.css").read_text(encoding="utf-8")


def _keyframes_body(name: str) -> str:
    m = re.search(rf"@keyframes {name} \{{(.*?)^}}", CSS, re.S | re.M)
    assert m, f"@keyframes {name} missing"
    return m.group(1)


def test_alert_days_get_bigger_icons():
    m = re.search(r"\.fday\.alert \.ic\s*\{[^}]*width:\s*(\d+)px", CSS)
    assert m, "alert days still use the 20px icon"
    assert 28 <= int(m.group(1)) <= 32


def test_hail_bounces_on_a_ground_line():
    assert "wx-gnd" in TPL, "hail icon has no ground line"
    body = _keyframes_body("wx-hailb")
    # falls to the line, then hops up at least once more
    hit = re.search(r"translateY\(0[^)]*\)(.*)translateY\(-", body, re.S)
    assert hit, "hail never bounces back up after landing"


def test_zonda_has_sweeping_wind_and_a_tumbling_leaf():
    assert "wx-gust" in TPL and "wx-leaf" in TPL
    body = _keyframes_body("wx-tumble")
    assert "rotate(" in body and "translate(" in body


def test_frost_twinkles_and_the_frost_line_grows():
    assert "wx-flake" in TPL and "wx-creep" in TPL
    assert "scale(" in _keyframes_body("wx-twinkle")
    assert "stroke-dashoffset" in _keyframes_body("wx-creep")


def test_loops_are_slow_with_a_rest():
    """Every hazard loop runs 2.4s+ so there's a quiet tail between cycles."""
    for name in ("wx-hailb", "wx-tumble", "wx-gust", "wx-twinkle", "wx-creep"):
        m = re.search(rf"animation:\s*{name}\s+([\d.]+)s", CSS)
        assert m, f"{name} not wired"
        assert float(m.group(1)) >= 2.4, f"{name} loops too fast"


def test_reduced_motion_rest_state_is_visible():
    """A frozen loop should look intentional: hail rests on the ground,
    the frost line stays drawn."""
    body = _keyframes_body("wx-hailb")
    assert re.search(r"100%\s*\{[^}]*opacity:\s*1", body)
    body = _keyframes_body("wx-creep")
    assert re.search(r"100%\s*\{[^}]*opacity:\s*1", body)
