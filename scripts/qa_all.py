"""One-command QA sweep: viewport checks, motion report, browser e2e.

Brings up a throwaway runserver on :8024 (DEBUG, temp sqlite — nothing
touches the real db.sqlite3), runs scripts/measure_viewport.py and
scripts/motion_review.py against it, then tears the server down by PID
before the pytest browser suites bring up their own.

    uv run python scripts/qa_all.py                 # everything
    uv run python scripts/qa_all.py --shots DIR     # + 375px screenshots
    uv run python scripts/qa_all.py --skip-e2e      # partial sweeps
    uv run python scripts/qa_all.py -- -k roots     # extra args to pytest
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import browser_harness as bh  # noqa: E402

PY = sys.executable


def _run(name, argv, **kw):
    """Stream a step's output; return its exit code."""
    print(f"\n{'=' * 70}\n  {name}\n  $ {' '.join(str(a) for a in argv)}\n{'=' * 70}")
    t0 = time.monotonic()
    code = subprocess.run(argv, cwd=ROOT, **kw).returncode  # noqa: S603 - fixed argv, no shell
    print(f"--- {name}: {'FAIL' if code else 'ok'} ({time.monotonic() - t0:.0f}s)")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shots", metavar="DIR", help="forwarded to measure_viewport --shots")
    ap.add_argument("--skip-viewport", action="store_true")
    ap.add_argument("--skip-motion", action="store_true")
    ap.add_argument("--skip-e2e", action="store_true")
    ap.add_argument(
        "pytest_args",
        nargs=argparse.REMAINDER,
        help="everything after -- goes to the e2e pytest call",
    )
    args = ap.parse_args()
    extra = args.pytest_args[1:] if args.pytest_args[:1] == ["--"] else args.pytest_args

    results = {}

    if not (args.skip_viewport and args.skip_motion):
        server = bh.DevServer()
        print(f"qa_all: starting throwaway dev server on {bh.BASE} (temp sqlite)")
        server.start()
        try:
            # The steps shell out to manage.py to seed — run them under the
            # server's env so dev_qa_seed lands in the same temp sqlite.
            if not args.skip_viewport:
                cmd = [PY, "scripts/measure_viewport.py", "--port", str(bh.PORT)]
                if args.shots:
                    cmd += ["--shots", args.shots]
                results["measure_viewport"] = _run("measure_viewport", cmd, env=server.env)
            if not args.skip_motion:
                results["motion_review"] = _run(
                    "motion_review",
                    [PY, "scripts/motion_review.py", "--port", str(bh.PORT), "--amp"],
                    env=server.env,
                )
        finally:
            print(f"qa_all: stopping dev server pid {server.proc.pid}")
            server.stop()

    if not args.skip_e2e:
        results["browser_tests"] = _run(
            "browser tests",
            [PY, "-m", "pytest", "-m", "browser", "-q", *extra],
        )

    print(f"\n{'=' * 70}\n  summary\n{'=' * 70}")
    for name, code in results.items():
        print(f"  {name:<18} {'FAIL' if code else 'ok'}")
    sys.exit(1 if any(results.values()) else 0)


if __name__ == "__main__":
    main()
