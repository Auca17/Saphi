# Weather: forecasts, alerts and precautions (M4)

How `apps/weather` works: a daily cron fetches the 5-day Open-Meteo forecast
per zone in use, `services.alerts_for_day()` turns each day into alerts, and
`services.precautions()` maps alerts + plant traits to advice cards on Inicio.

## Zones and coordinates

The waitlist `Zone` choices each get one representative point (rounded to 2
decimals; Open-Meteo snaps to its own ~10 km grid anyway):

| Zone | lat | lon | Note |
|---|---|---|---|
| `capital` | -32.89 | -68.84 | Mendoza Capital |
| `godoy_cruz` | -32.93 | -68.84 | Godoy Cruz |
| `guaymallen` | -32.90 | -68.70 | Guaymallén |
| `las_heras` | -32.85 | -68.80 | Las Heras |
| `lujan_de_cuyo` | -33.04 | -68.88 | Luján de Cuyo |
| `maipu` | -32.98 | -68.79 | Maipú |
| `san_martin` | -33.08 | -68.47 | San Martín (este) |
| `tunuyan` | -33.58 | -69.02 | Tunuyán (Valle de Uco) |
| `san_rafael` | -34.62 | -68.33 | San Rafael (sur) |
| `otra` | -32.89 | -68.84 | anywhere else → Capital as default |

`zones_in_use()` fetches zones that appear on `accounts.User.zone` or
`waitlist.Signup.zone`; empty → Capital only.

## fetch_forecast (daily cron)

```
uv run python manage.py fetch_forecast
```

Requests `OPEN_METEO_URL` with exactly the BUILD.md `daily=` params
(`temperature_2m_max/min`, `precipitation_sum`, `precipitation_probability_max`,
`wind_gusts_10m_max`, `relative_humidity_2m_min`, `weather_code`,
`relative_humidity_2m_max`, `et0_fao_evapotranspiration`) plus hourly
`dew_point_2m` (Open-Meteo has no daily dew point; we keep the day's minimum),
`timezone=America/Argentina/Mendoza`, `forecast_days=5`. Rows upsert on
`(zone, date)` so re-runs are idempotent. HTTP: 15 s timeout, 3 attempts with
1 s/2 s backoff. A failed zone keeps its last good rows; the command exits
non-zero **only when every zone failed**. Tests replay recorded JSON
(`tests/fixtures/open_meteo.json`) — never the network.

## Alerts (per forecast day)

| Alert | Rule |
|---|---|
| Granizo | `weather_code` is 96 or 99 (WMO thunderstorm with hail) |
| Helada | `temperature_2m_min` ≤ 2 °C |
| Helada negra | `temperature_2m_min` ≤ 4 °C **and** the day's minimum hourly `dew_point_2m` ≤ −2 °C. Missing dew point does not fire. The classic helada rule is unchanged. |
| Zonda | `temperature_2m_max` ≥ 32 °C **and** `wind_gusts_10m_max` ≥ 45 km/h **and** `relative_humidity_2m_min` ≤ 20 % |
| Calor | `temperature_2m_max` ≥ 32 °C and **not** Zonda |
| Lluvia | `precipitation_sum` ≥ 20 mm |

**Zonda is a heuristic**, not an official alert class: there is no open feed
for the Zonda wind, so we approximate it with the hot + gusty + very dry
signature it produces. Thresholds are first guesses — tune with real events
before treating them as calibrated. A day can carry several alerts; the strip
shows the most severe (granizo > zonda > helada > helada negra > lluvia > calor), the day
sheet lists them all.

## Precautions

Logic and Rioplatense copy are ported verbatim from the prototype
(`precautions()`): hail covers harvest plants and `softLeaf` ornamentals,
Zonda warns about potted and young plants, ≥ 20 mm rain lifts `lowFruit`,
a wet week (≥ 20 mm total) tones watering down **while teaching to check the
soil** — Saphi never says "skip watering" without a soil sensor (CR-8) —
heat warns `heatBolt`, frost warns `frostTender`.

`services.user_plant_traits(user)` reads the user's placements from
`apps/spaces` (every space, garden and harvest): species traits, whether the
plant is potted, and whether it sits in a harvest space.

## Open question — web push notifications

**Out of scope for this PR**: alerting by push needs founder setup.

1. Generate a VAPID keypair once: `npx web-push generate-vapid-keys`
   (or Python `py_vapid`).
2. Set `VAPID_PUBLIC_KEY` and `VAPID_PRIVATE_KEY` in Render env vars and
   `.env.example` placeholders — never commit the private key.
3. Add a `PushSubscription` model (endpoint + `p256dh` + `auth` per user)
   and a subscribe endpoint.
4. Expose the public key to templates; service worker registers a `push`
   handler; client calls `pushManager.subscribe()`.
5. Add `pywebpush`; send after `fetch_forecast` when a day newly turns into
   an alert (diff previous vs. new `alerts_for_day`).
6. iOS only receives pushes when the app is installed as a PWA.
