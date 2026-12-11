"""P1 server-side measurement: SQL query count and wall time per endpoint.

Uses the Django test client against the development database, counting every
statement through ``CaptureQueriesContext`` (session load, middleware and the
view itself — the honest per-request cost). Timings are medians over
``--runs`` repeats after one warm-up pass.

Fixtures come from the same DEBUG-only commands the browser QA scripts use:
``dev_qa_seed`` (user + zone + nursery + example spaces + a 5-day forecast
fixture) and ``dev_login_cookie`` (a real ``sessionid``). A second space is
seeded with ``--placements N`` rows to measure the sandbox under load.

Usage (dev database must be migrated):

    uv run python scripts/measure_queries.py
    uv run python scripts/measure_queries.py --runs 9 --placements 200 --json docs/baseline.json

Exits non-zero when a response is not 200 (a redirect to /entrar/ or a 500
would silently falsify the table). Prints a plain table; --json also writes
the raw measurements for docs/performance.md.
"""

import argparse
import json
import os
import statistics
import sys
import time
from io import StringIO
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.core.management import call_command  # noqa: E402
from django.db import connection  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from apps.spaces.models import Placement, Space  # noqa: E402

QA_EMAIL = "qa-perf@saphi.test"
DEFAULT_PLACEMENTS = 200


def manage(command, *args, **kwargs):
    """Run a management command, returning captured stdout."""
    out = StringIO()
    call_command(command, *args, stdout=out, **kwargs)
    return out.getvalue().strip()


def seed_big_space(user, plant_count):
    """One harvest space with `plant_count` placements on a regular grid.

    Species rotate through a small mix so pair-relation checks also fire;
    positions sit on a 40 cm grid over a large bed — an extreme but valid
    layout a user could reach by duplicating plants.
    """
    from apps.catalog.models import Plant

    space = Space.objects.filter(user=user, name="Medición 200").first()
    if space is None:
        space = Space.objects.create(
            user=user,
            kind=Space.Kind.HARVEST,
            name="Medición 200",
            width_cm=1200,
            length_cm=1200,
            depth_cm=60,
            cell_size_cm=10,
        )
    existing = space.placements.count()
    if existing >= plant_count:
        return space
    slugs = ["tomate", "lechuga", "zanahoria", "cebolla", "albahaca", "morron", "zapallito"]
    plants = {p.slug: p for p in Plant.objects.filter(slug__in=slugs)}
    if not plants:
        raise RuntimeError("catalog is empty — run migrations first")
    cols = 20
    step = 55  # cm — dense on purpose: overlapping spreads stress the rules
    for i in range(existing, plant_count):
        x = 40 + (i % cols) * step
        y = 40 + (i // cols) * step
        Placement.objects.create(
            space=space,
            plant=plants[slugs[i % len(slugs)]],
            x_cm=x,
            y_cm=y,
        )
    return space


def measure(client, method, path, body=None, runs=5):
    """Median query count and ms for one request after a warm-up pass.

    Accept-Encoding: gzip is sent on every request so `bytes` is the real
    on-the-wire size the middleware emits (the test client does not
    decompress response.content).
    """
    headers = {"HTTP_HX_REQUEST": "false", "HTTP_ACCEPT_ENCODING": "gzip"}
    if method == "PATCH":
        do = lambda: client.patch(path, data=body or {}, content_type="application/json", **headers)  # noqa: E731
    else:
        do = lambda: client.get(path, **headers)  # noqa: E731

    response = do()  # warm-up: template caches, lazy imports
    status = response.status_code
    qs, ms = [], []
    for _ in range(runs):
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            response = do()
        ms.append((time.perf_counter() - t0) * 1000)
        qs.append(len(ctx.captured_queries))
    return {
        "status": status,
        "queries": statistics.median(qs),
        "ms": round(statistics.median(ms), 1),
        "bytes": len(response.content),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", type=int, default=5, help="measured repeats per endpoint")
    ap.add_argument("--placements", type=int, default=DEFAULT_PLACEMENTS)
    ap.add_argument("--json", metavar="FILE", help="also write raw results as JSON")
    ap.add_argument("--only", nargs="+", help="limit to these labels")
    args = ap.parse_args()

    from django.conf import settings
    from django.contrib.auth import get_user_model

    # The test client sends Host: testserver; admit it for measurement.
    settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, "testserver"]

    seed = json.loads(manage("dev_qa_seed", email=QA_EMAIL))
    session_key = manage("dev_login_cookie", email=QA_EMAIL)
    user = get_user_model().objects.get(email=QA_EMAIL)
    big = seed_big_space(user, args.placements)

    garden = seed["garden_pk"]
    nursery = seed["nursery_slug"]
    big_pl = big.placements.order_by("id").first()

    client = Client()
    authed = Client()
    authed.cookies["sessionid"] = session_key

    endpoints = [
        ("landing", client, "GET", "/"),
        ("landing /v/", client, "GET", f"/v/{nursery}/"),
        ("catalog", client, "GET", "/catalogo/"),
        ("plant sheet", client, "GET", "/catalogo/tomate/"),
        ("glossary", client, "GET", "/glosario/"),
        ("inicio", authed, "GET", "/inicio/"),
        ("jardin", authed, "GET", "/jardin/"),
        ("sandbox page", authed, "GET", f"/espacios/{garden}/"),
        ("api state", authed, "GET", f"/api/espacios/{garden}/"),
        ("api roots", authed, "GET", f"/api/espacios/{garden}/raices/"),
        ("perfil", authed, "GET", "/perfil/"),
        ("logros", authed, "GET", "/perfil/logros/"),
        (f"sandbox x{args.placements}", authed, "GET", f"/espacios/{big.pk}/"),
        (f"api state x{args.placements}", authed, "GET", f"/api/espacios/{big.pk}/"),
        (f"api roots x{args.placements}", authed, "GET", f"/api/espacios/{big.pk}/raices/"),
        (
            f"api patch x{args.placements}",
            authed,
            "PATCH",
            f"/api/espacios/{big.pk}/plantas/{big_pl.pk}/",
            {"notes": "perf run"},
        ),
    ]

    results = []
    failed = False
    print(f"{'endpoint':<22}{'status':>7}{'queries':>8}{'ms':>9}{'bytes':>9}")
    for label, c, method, path, *rest in endpoints:
        if args.only and not any(o in label for o in args.only):
            continue
        r = measure(c, method, path, body=rest[0] if rest else None, runs=args.runs)
        r["label"] = label
        r["path"] = path
        results.append(r)
        failed |= r["status"] != 200
        print(
            f"{label:<22}{r['status']:>7}{r['queries']:>8.0f}{r['ms']:>9.1f}{r['bytes']:>9}"
        )
        if r["status"] != 200:
            print(f"    -> {path} returned {r['status']} — measurement invalid")

    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2) + "\n")
        print(f"\nwrote {args.json}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
