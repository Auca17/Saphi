# Saphi

Mobile-first web app to plan and care for gardens and home harvests, starting in Mendoza, Argentina.

- **Live prototype:** https://claude.ai/artifact/Q6LCHyEBq3khP7uZvdvwQU (source: [`prototype/saphi-prototype.html`](prototype/saphi-prototype.html))
- **PRD:** [English](docs/PRD.md) · [Español](docs/PRD.es.md)
- **Build guide for coding agents:** [`docs/BUILD.md`](docs/BUILD.md) · handoff prompts in [`docs/handoff/`](docs/handoff/)
- **Decisions:** [`docs/adr/`](docs/adr/README.md)
- **Validation guide:** [`docs/validation/interview-guide.md`](docs/validation/interview-guide.md)
- **Product context:** [`PRODUCT.md`](PRODUCT.md)
- **Deploy:** [`docs/DEPLOY.md`](docs/DEPLOY.md) (Render + Supabase Postgres)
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
