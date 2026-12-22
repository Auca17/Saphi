"""Vercel build step: prepare the database, for production deployments only.

Preview deployments (any branch but ``main``) must never change the schema
people are using, so they skip this. ``collectstatic`` is not here because
Vercel runs it by itself. See docs/DEPLOY-VERCEL.md.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMMANDS = (
    ("migrate", "--noinput"),
    ("createcachetable",),
)


def main() -> int:
    target = os.environ.get("VERCEL_ENV", "")
    if target != "production":
        print(f"vercel_build: '{target or 'unknown'}' deployment, database left untouched")
        return 0
    if not os.environ.get("CRON_SECRET"):
        print("vercel_build: CRON_SECRET is not set, the daily forecast would never run")
        return 1
    for command in COMMANDS:
        print("vercel_build: manage.py", *command, flush=True)
        subprocess.run([sys.executable, "manage.py", *command], cwd=ROOT, check=True)  # noqa: S603
    return 0


if __name__ == "__main__":
    sys.exit(main())
