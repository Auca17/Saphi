"""Repo hygiene: no git conflict markers may ever reach tracked files.

A past merge once shipped `<<<<<<<` / `=======` / `>>>>>>>` markers into
README.md. This guard scans every tracked text file (`git ls-files`) and
fails naming the offending file and lines, so it can never happen again.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MARK_OURS = re.compile(r"^<{7} ")
MARK_BASE = re.compile(r"^\|{7} ")
MARK_THEIRS = re.compile(r"^>{7} ")
MARK_SEP = re.compile(r"^={7}\s*$")


def _tracked_text_files():
    """(name, text) for each tracked file; binary files are skipped."""
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
    ).stdout
    for name in out.decode().split("\0"):
        if not name:
            continue
        data = (ROOT / name).read_bytes()
        if b"\0" in data[:8192]:  # same NUL heuristic git uses for "binary"
            continue
        yield name, data.decode("utf-8", errors="replace")


def marker_lines(text: str) -> list[int]:
    """Line numbers holding a real conflict marker.

    `<<<<<<< ` and `>>>>>>> ` count at line start; a `=======` line only
    counts while sitting between them (plain separator lines are legit).
    """
    bad, in_conflict = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if MARK_OURS.match(line) or MARK_BASE.match(line):
            in_conflict = True
            bad.append(n)
        elif MARK_THEIRS.match(line):
            in_conflict = False
            bad.append(n)
        elif in_conflict and MARK_SEP.match(line):
            bad.append(n)
    return bad


def test_tracked_files_have_no_conflict_markers():
    offenders = [
        f"{name}: lines {lines}"
        for name, text in _tracked_text_files()
        if (lines := marker_lines(text))
    ]
    assert not offenders, "git conflict markers committed:\n" + "\n".join(offenders)


def test_marker_detector_catches_a_real_conflict():
    text = "ok\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> branch\nok\n"
    assert marker_lines(text) == [2, 4, 6]


def test_marker_detector_ignores_lookalikes():
    assert marker_lines("=======\nplain separator, no markers around") == []
    assert marker_lines("======  wrong width is not a marker") == []
    assert marker_lines("<<<<<<<no space after the arrows") == []
