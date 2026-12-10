"""Sandbox micro-motion: drop settle puff, badge pop-once.

Grep-based pins on static/js/sandbox.js + static/css/sandbox.css: the JS
emits the markup hooks, the CSS owns the keyframes (transform/opacity
only — layout properties are pinned separately in the P4 guard).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")


def _keyframes(name):
    m = re.search(rf"@keyframes {name}\s*\{{(.*?)\n\}}", CSS, re.S)
    assert m, f"sandbox.css: @keyframes {name} missing"
    return m.group(1)


class TestSettlePuff:
    def test_drop_emits_puff_dots(self):
        """A dropped plant gets 3-4 fading dust dots at its base."""
        m = re.search(r'settleUid === p\.uid[\s\S]{0,500}?class="puff"', JS)
        assert m, "sandbox.js never emits .puff for the settled plant"
        assert re.search(r'class="pd"', JS), "puff markup has no .pd dots"

    def test_puff_keyframes_fade_and_drift(self):
        body = _keyframes("puffDot")
        assert "opacity" in body
        assert "transform" in body
        assert ".pl.settle .puff" in CSS

    def test_puff_animates_once(self):
        m = re.search(r"animation:\s*puffDot[^;}]*", CSS)
        assert m and "forwards" in m.group(0), (
            "puff must end invisible (forwards), not loop"
        )


class TestBadgePopOnce:
    def test_badge_marks_only_new_flags(self):
        """.pop goes on a flag badge only the first time it appears;
        a seen-set keyed by uid prevents a pop on every redraw."""
        assert re.search(r"class=\"flag-badge[^\"]*\"", JS) or "flag-badge" in JS
        assert "seenBadges" in JS, "no seen-set: badge would pop every redraw"
        assert re.search(r"pop", JS)

    def test_badge_pop_keyframes(self):
        body = _keyframes("badgePop")
        assert "transform" in body and "opacity" in body
