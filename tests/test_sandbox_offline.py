"""Sandbox offline rules (F3): viewing works from cache, but every edit is
blocked with a clear message — no sync queue yet, and drag/undo can never
silently lose a change the server did not keep.

Grep-based pins on static/js/sandbox.js, same convention as
tests/test_sandbox_motion.py.
"""

import re
from pathlib import Path

JS = (Path(__file__).resolve().parent.parent / "static/js/sandbox.js").read_text(encoding="utf-8")


def test_offline_detection_uses_navigator_online():
    assert "navigator.onLine" in JS


def test_the_blocked_message_is_clear_rioplatense():
    assert "Estás sin conexión" in JS
    assert "vuelva la señal" in JS


def test_mutating_actions_are_blocked_while_offline():
    """Every data-act that writes (place/season/pot/dup/remove/…) is gated."""
    assert re.search(r"MUTATING\s*=\s*new Set", JS), "no MUTATING action set"
    assert re.search(r"MUTATING\.has\(act\)\s*&&\s*offline\(\)", JS) or re.search(
        r"offline\(\)\s*&&\s*MUTATING\.has\(act\)", JS
    ), "mutating actions are not gated on offline()"


def test_drag_commit_is_blocked_before_mutating_position():
    """Offline drop must bail before p.x/p.y are written, so the plan snaps
    back instead of showing a move the server never got."""
    m = re.search(r"const commit = \(d\) => \{(?P<body>[\s\S]*?)\n  \};", JS)
    assert m, "drag commit not found"
    body = m.group("body")
    assert "offline()" in body
    assert body.index("offline()") < body.index("d.p.x =")


def test_keyboard_move_is_blocked_while_offline():
    keydown = JS.split('addEventListener("keydown"', 1)[1]
    move = keydown.split("pushPatch", 1)[0]
    assert "offline()" in move


def test_undo_keeps_its_history_entry_when_offline():
    """history.pop() must run only after the offline check."""
    undo = JS.split("async function undo()", 1)[1].split("function updateUndoBtn", 1)[0]
    assert undo.index("offline()") < undo.index("history.pop()")


def test_failed_patch_rolls_the_plant_back():
    """A mid-edit network drop restores the pre-drag position; undo puts
    its history entry back — the plan never shows a change the server lost."""
    undo = JS.split("async function undo()", 1)[1].split("function updateUndoBtn", 1)[0]
    assert "history.push(h)" in undo, "undo never restores its history entry"
    assert re.search(r"catch \(e\) \{[^}]*restore\(e\)", undo)
    # drag/keyboard rollback restores the pre-edit position
    assert re.search(r"catch \(e\) \{[\s\S]{0,300}?Object\.assign\(d\.p, h\.before\)", JS), (
        "drag commit never rolls the plant back on failure"
    )
