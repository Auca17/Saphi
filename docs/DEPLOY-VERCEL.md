# Deploy Saphi to Vercel + Supabase

The repository is ready; you create the project and paste the secrets.
Render still works too: see [`DEPLOY.md`](DEPLOY.md).

**Plan:** Vercel's free Hobby plan is for
[personal, non-commercial use](https://vercel.com/legal/terms). It fits trying
the app on your phone. Move to Pro before Saphi charges anyone.

## 1. Get the database string

In Supabase, open **Connect** and copy the **Transaction pooler** string
(port **6543**), then put your database password in it. Use this one and not the
Session pooler: Vercel runs many short-lived copies of the app, and each one
would hold a session. SSL is enforced by the settings.

## 2. Import the repository

1. In [vercel.com/new](https://vercel.com/new), import `Saphi`. Vercel detects
   Django by itself; leave the build settings alone.
2. Add these environment variables for **Production** only:

   | Variable | Value |
   |---|---|
   | `DJANGO_SECRET_KEY` | a long random string (command below) |
   | `CRON_SECRET` | another long random string |
   | `DATABASE_URL` | the string from step 1 |
   | `EMAIL_URL` | your provider, e.g. `smtp+tls://user:password@smtp.provider.com:587` |
   | `DEFAULT_FROM_EMAIL` | `Saphi <hola@yourdomain>`, a sender your provider verified |
   | `FOUNDER_CONTACT_EMAIL` | the address shown on `/privacidad/` |

   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

3. Keep **Enable access to System Environment Variables** on. The allowed hosts,
   the email links and the proxy settings come from there.
4. Deploy.

Do not set `DEBUG`. It is off by default and must stay off.

## 3. What happens on each push

- **`main`:** Vercel installs, collects static files, runs
  `scripts/vercel_build.py` (`migrate` and `createcachetable`) and publishes.
  The installed app then offers the new version.
- **Any other branch:** the build never touches the database. With the
  variables set for Production only, preview deployments fail on purpose
  (`DJANGO_SECRET_KEY is required on Vercel`), so a test branch cannot reach
  real data. To use previews, create a second Supabase project, migrate it and
  set its values for the **Preview** environment.

Migrations run before the new version goes live, so the old version serves for
a moment on the new schema. Rolling back in Vercel does not undo a migration.

## 4. Daily job

`vercel.json` schedules `/api/cron/diario/` at 09:00 UTC (06:00 in
Mendoza; on Hobby it can start up to 15 minutes later). It
deletes expired login codes and refreshes the forecast. Vercel sends
`CRON_SECRET` by itself; any other caller gets a 401. Run it once by hand from
the project's **Schedules** page after the first deployment, so the forecast is
not empty until the next morning.

## 5. Create your admin user

There is no shell on Vercel. From your computer, with `DATABASE_URL` set to the
same string in that terminal only:

```bash
uv run python manage.py createsuperuser
```

## 6. Check it

- `/healthz` answers `ok`, and `/catalogo/` lists the plants.
- Share a space and open its postal: it reads the fonts from disk, so it proves
  the static files reached the function.
- Ask for a login code and confirm the email arrives.
- On the phone, open the production URL and choose **Install app**.

With a custom domain, add it in **Settings → Domains** and also set
`ALLOWED_HOSTS` and `SITE_URL` for it.
