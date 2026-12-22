# Deploy Saphi to Render + Supabase

For Vercel, see [`DEPLOY-VERCEL.md`](DEPLOY-VERCEL.md).

Step-by-step for the founder. You create the accounts; the repo already has
everything else. Total time: ~15 minutes.

**What gets created:** a Render **Web Service** (runs Django + gunicorn,
serves HTTPS at `https://<name>.onrender.com`) connected to the existing
**Supabase** Postgres database (project `saphi`, ref `vcgehkmktbeywdgkwqor`,
region sa-east-1 — São Paulo). Supabase is used **only as Postgres**: Django
keeps its own auth, migrations and admin. Render redeploys automatically on
every push to `main`.

## 1. Get the Supabase connection string

1. Open the Supabase project → **Project Settings → Database** →
   **Reset database password** and save the new password somewhere safe.
2. In the dashboard's **Connect** dialog, copy the **Session pooler**
   connection string. Use the pooler — not the direct `db.*.supabase.co`
   host — because the direct host is IPv6-only and Render has no IPv6.
   It looks like:
   `postgresql://postgres.vcgehkmktbeywdgkwqor:<password>@aws-1-sa-east-1.pooler.supabase.com:5432/postgres`
3. Paste in the password from step 1 and append `?sslmode=require` to the
   string. That is your `DATABASE_URL`.

## 2. Deploy the Render web service

1. Sign up at [render.com](https://render.com) with your GitHub account.
2. Dashboard → **New +** → **Blueprint** → pick the `Saphi` repository.
   Render reads `render.yaml` automatically.
3. When asked, fill in the environment variables marked `sync: false`:

   | Variable | Value |
   |---|---|
   | `ALLOWED_HOSTS` | `<your-service>.onrender.com` (no `https://`, no trailing `/`) |
   | `CSRF_TRUSTED_ORIGINS` | `https://<your-service>.onrender.com` |
   | `DATABASE_URL` | the Supabase Session pooler string from step 1 |
   | `FOUNDER_CONTACT_EMAIL` | the email shown on `/privacidad/` for data requests |

   `DJANGO_SECRET_KEY` is generated for you. `DEBUG=false` is already set —
   leave it. `TRUSTED_PROXY_HOPS=1` is also already set: Render's proxy
   appends the client IP as the last `X-Forwarded-For` entry, so one hop is
   trusted when resolving client IPs for the login rate limits (any other
   entry in the header is client-controlled and ignored).
4. **Deploy**. The build installs dependencies with `uv`, collects static
   files, runs migrations and `createcachetable`. Login rate limits are
   database rows (`accounts.RateLimitCounter`), shared across workers and
   restarts; the daily `purge_login_codes` cron also deletes expired ones. Watch the logs
   until you see `Listening at: http://0.0.0.0:...`.

## 3. Create your admin user

In the Render dashboard: service → **Shell** tab → run:

```bash
uv run python manage.py createsuperuser
```

## 4. Create nurseries and QR cards

1. Open `https://<your-service>.onrender.com/admin/` and log in.
2. **Waitlist → Nurseries → Add**: name, zone, contact. The `slug` field
   fills itself from the name.
3. Back in the list, select the nursery → action **Download QR card (PNG)**
   (SVG also available). Each QR encodes
   `https://<your-service>.onrender.com/v/<slug>/` with the nursery name
   printed below — print it for the counter.
4. For social posts use `https://<your-service>.onrender.com/l/<slug>/`.

## 5. Verify it works

- `https://<your-service>.onrender.com/healthz` → `ok`.
- `/` shows the landing; submit your own number, check it appears in
  **Waitlist → Signups**.
- Scan the QR with a phone → the landing shows
  "Te lo recomienda <nursery>"; **Waitlist → Nurseries → Estadísticas**
  counts the visit.
- On Android Chrome, the browser offers **"Install app"** (PWA needs HTTPS,
  which Render provides).
- `/robots.txt` lists the private areas and points to `/sitemap.xml`, which
  lists the landing, the catalog, the glossary and the privacy page.
- Paste the site URL into a WhatsApp chat: the preview shows the Saphi card
  (`static/icons/share-card.png`, regenerated with
  `uv run python scripts/generate_share_card.py`). A shared space link
  (`/p/<token>/`) previews that space's postal instead. WhatsApp caches
  previews, so test with a URL it has not seen yet (e.g. add `?v=2`).
- Once the final domain is live, submit `https://<domain>/sitemap.xml` in
  Google Search Console so the catalog gets indexed.

## 6. Email for login codes

Saphi has no passwords: people sign in with a 6-digit code emailed to them,
so the site needs a real email backend before accounts can be used.

- **Email config is required in production.** With `DEBUG=false` and no
  email settings the app refuses to boot (`ImproperlyConfigured` at
  startup) — fail-closed, so login codes are never silently dropped. The
  console backend is only used when `DEBUG=true`.
- Set these in Render → Environment:

  | Variable | Value |
  |---|---|
  | `EMAIL_URL` | your provider's SMTP URL, e.g. `smtp+tls://user:password@smtp.provider.com:587` |
  | `DEFAULT_FROM_EMAIL` | `Saphi <hola@yourdomain>` — match your provider's verified sender |

  (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and
  `EMAIL_USE_TLS` also work if the provider gives you fields instead of a
  URL; `EMAIL_URL` wins when both are set.)

**Open question — provider not chosen yet.** Any SMTP service with a free
tier works (e.g. Brevo, Resend via SMTP, Amazon SES). Needs a verified
sender address, which usually means a domain. Pick one when the domain is
decided; deliverability for 6-digit codes is the only requirement.

## 7. HSTS

HSTS tells browsers to only ever use HTTPS for the site. With `DEBUG=false`
it is on by default with a one-hour `max-age`, which is easy to walk back
while the production domain may still change. Once the final domain is
confirmed working over HTTPS, raise it in the dashboard:

```bash
SECURE_HSTS_SECONDS=31536000
```

Raise it *after* verification — if something is wrong, the lock-in lasts a
year. `SECURE_HSTS_INCLUDE_SUBDOMAINS=true` extends it to every subdomain;
leave it off unless all of them serve HTTPS.

## 8. Housekeeping — cron jobs

Two management commands should run as Render **Cron Jobs** (same repository,
same env vars; command prefix `cd /opt/render/project/src &&`). Render cron
schedules are UTC — Mendoza is UTC-3 year-round.

| Job | Schedule (UTC) | Local time | Command |
|---|---|---|---|
| Forecast refresh | `0 9 * * *` | ~06:00 ART daily | `uv run python manage.py fetch_forecast` |
| Purge login codes | `0 6 * * *` | ~03:00 ART daily | `uv run python manage.py purge_login_codes` |

`fetch_forecast` keeps Inicio's 5-day strip fresh; a zone that fails keeps
its last good rows and the job only fails when every zone fails.
`EmailLoginCode` rows delete themselves on use but linger when a code is
requested and never tried — purging is hygiene, not correctness. Cron jobs
need a paid plan — optional for both; the rows are harmless, just untidy.

## Notes

- **No real-time:** the free Render plan sleeps after inactivity; the first
  hit after sleep takes ~30 s. Upgrade later if it matters.
- **Supabase free tier pauses** the project after 7 days of inactivity —
  the site then fails until you restore it from the Supabase dashboard
  (one click, no data loss). Hitting the site regularly keeps it awake.
- **Connection pooling:** `DATABASES["default"]` already sets
  `conn_max_age=600` (10-minute persistent connections), which is
  compatible with the Session pooler — no change needed.
- **Phone on the same Wi-Fi** (local dev): pages work over `http://`, but the
  service worker and "install app" need HTTPS — test installation on the
  Render URL.
- **Custom domain later:** add it in Render → Settings → Custom Domains, then
  add the domain to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. Existing QR
  cards keep working.
