# Saphi

Mobile-first web app to plan and care for gardens and home harvests, starting in Mendoza, Argentina.

- **Live prototype:** https://claude.ai/artifact/Q6LCHyEBq3khP7uZvdvwQU (source: [`prototype/saphi-prototype.html`](prototype/saphi-prototype.html))
- **PRD:** [English](docs/PRD.md) · [Español](docs/PRD.es.md)
- **Build guide for coding agents:** [`docs/BUILD.md`](docs/BUILD.md) · handoff prompts in [`docs/handoff/`](docs/handoff/)
- **Decisions:** [`docs/adr/`](docs/adr/README.md)
- **Validation guide:** [`docs/validation/interview-guide.md`](docs/validation/interview-guide.md)
- **Product context:** [`PRODUCT.md`](PRODUCT.md)
- **Deploy:** [`docs/DEPLOY.md`](docs/DEPLOY.md) (Render + Supabase Postgres) or [`docs/DEPLOY-VERCEL.md`](docs/DEPLOY-VERCEL.md) (Vercel)
- **Procedural plant art:** [`docs/plant-art.md`](docs/plant-art.md) · staff gallery at `/arte/`

## Development

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env          # fill DJANGO_SECRET_KEY, keep DEBUG=True
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver 0.0.0.0:8000
```

- Open `http://localhost:8000` — the waitlist landing. The admin is at `/admin/`.
- Sign-in at `/entrar/` is passwordless: in dev the 6-digit code prints to the runserver console (console email backend).
- Phone on the same Wi-Fi: add your LAN IP to `ALLOWED_HOSTS` in `.env` and open `http://<lan-ip>:8000`. The service worker and "install app" need HTTPS (see `docs/DEPLOY.md`).
- Weather on `/inicio/` needs one local fetch: `uv run python manage.py fetch_forecast` (see `docs/weather.md` for zones, alerts and the cron setup).

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

### Quality checks

Browser QA (overflow, tap targets ≥ 44 px, axe-core on every page at 320/375/414 px, light and dark):

```bash
uv run python manage.py runserver 8008          # dev server must be running
uv run python manage.py dev_qa_seed --email qa-mobile@saphi.test   # demo space + hail/Zonda forecast
uv run --with websocket-client python scripts/measure_viewport.py
```

The script drives headless Chrome against the running server, logs in through the
DEBUG-only `dev_login_cookie` command, and exits non-zero on any finding. Useful
flags: `--widths 375`, `--no-axe`, `--only inicio sandbox`, `--shots` (PNG per page
under `qa-shots/`). axe-core loads from a pinned cdnjs URL inside the script only —
never shipped to users.

Motion QA (frame contact sheets, per-element amplitude, render cost):

```bash
uv run python manage.py runserver 8017        # dev server must be running
uv run python manage.py dev_qa_seed --email motion@saphi.test
uv run --with websocket-client python scripts/motion_review.py --sheets qa-motion/before
uv run --with websocket-client python scripts/motion_review.py --amp --perf
```

`--sheets` tiles a timed frame sequence per scene into `hero-wind-*.png`,
`success-growth-*.png`, `weather-icons-*.png` and `growth-strip-*.png` (pass
`--dark` for the dark theme). `--amp` prints a table of median frame-diff per
element (per plant in the hero, per day icon on Inicio, per stage cell in the
plant sheet's growth strip, per seedling layer in the success sequence) —
compare before/after a motion change to prove amplitude moved where intended.
`--perf` diffs CDP `Performance.getMetrics` over a few seconds of animation
(script/layout/recalc cost; a rAF pump keeps headless frames honest).
`--shots DIR` saves one 375 px viewport frame per scene mid-motion —
that's how the `docs/screenshots/motion-*.png` PR evidence was made.
`--only hero success inicio sheet` picks scenes.
