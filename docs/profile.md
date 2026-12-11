# Profile: level, collection, achievements, account controls (M5)

`apps/gamification` owns the Perfil tab (`/perfil/`), the achievements page
(`/perfil/logros/`), the data export (`/perfil/datos.json`) and the account
deletion flow (`/perfil/borrar/` → `/cuenta-borrada/`).

Everything is computed from real data in `services.py` — no fake progress.

## Level

Points:

| signal | points |
|---|---|
| each space the user has | 10 |
| each placement across those spaces | 2 |
| each distinct species placed | 15 |
| each precaution marked done (`PrecautionDone`) | 5 |
| each calendar day with at least one space (since the earliest existing space was created, today included) | 1 |

Names and thresholds port the prototype's ladder verbatim:

0 Plantín · 60 Brote · 140 Cultivador · 240 Jardinero · 380 Paisajista ·
600 Maestro jardinero

`level_info(user)` returns the current level, points, points to the next
level and progress `pct` inside the current level.

## Collection

`collection(user)` returns one `CollectionItem` per catalog species, sorted
placed-first then rarity desc then name. `count` sums real plants
(`placement.count or plant.default_count or 1`); `first_planted` is the
earliest `planted_at`, falling back to `created_at.date()`. Species without
a placement render as soft silhouettes ("Sin descubrir", family shown,
`rarity × 10` points pill) to invite discovery — same idea as the prototype.

## Achievement chains

Six earnable chains ported from the prototype; tiers always recompute
live. `AchievementUnlock` rows are only a "was already celebrated" ledger
so the one-time `¡Nuevo logro!` banner + medal pop never repeats
(CSS-only, covered by the global `prefers-reduced-motion` rule).

Only chains whose counter has a real code path are listed — no
impossible achievements (founder review, R2).

| chain | key | measure | tiers |
|---|---|---|---|
| Coleccionista | `coleccionista` | distinct species placed | 5 / 15 / 30 |
| Constancia | `constancia` | consecutive Mon–Sun weeks with a space/placement created or a precaution done | 4 / 12 / 26 |
| Buenos vecinos | `buenos-vecinos` | spaces with 3+ placements and zero issues (`engine.compute_issues`) | 1 / 3 / 5 |
| Amigo de los polinizadores | `polinizadores` | max distinct pollinator species inside one space | 3 / 5 / 8 |
| Previsor del clima | `previsor-clima` | precautions done | 1 / 10 / 25 |
| Cosechador | `cosechador` | harvest log entries (`HarvestEntry`) | 1 / 10 / 50 |

### Future chains (parked, not rendered)

| chain | key | measure | tiers | needs |
|---|---|---|---|---|
| Lector de sol | `lector-sol` | sun-study photo analyses | 1 / 3 / 9 | sun-study photo analysis (PRD SU-5, P2; out of scope per BUILD.md §9) |

Decision (revision 1): parked chains were removed rather than redefined,
because any honest replacement (e.g. "plants past their expected harvest
date") would celebrate elapsed time the user never confirmed — fake
progress. They return when their data source ships; `cosechador` came
back with the harvest log (`HarvestEntry`, PRD CR-11).

Streak note: the current week only counts retroactively — if nothing
happened yet this week, the streak may still end at last week.

The prototype's `plus` flag / discount rewards are intentionally omitted
(ADR 0001: billing stays out of scope until validation passes).

## Account controls

- **Zona**: a select posting to the shared `weather-set-zone` endpoint
  with a same-site `next` param back to `/perfil/`.
- **Export**: `GET /perfil/datos.json` downloads
  `{exported_at, profile{email, zone, joined, level},
  spaces[…placements{…, harvests}], precautions_done,
  achievement_unlocks}` — only the requesting user's rows, served with
  `@never_cache` (`Cache-Control: private, no-store`).
- **Delete**: GET shows a confirm screen that requires typing the account
  email and lists everything that will be erased (including the waitlist
  signup when the account email matches one). POST deletes the user
  (cascade: spaces → placements → harvests, issue sightings, care task
  states, precaution dones, unlocks), their
  `EmailLoginCode` rows and email-keyed `RateLimitCounter` buckets, any
  `Signup` row with the same email (case-insensitive), and every
  `Session` row owned by them — then logs out and lands on
  `/cuenta-borrada/`. Signups that only left a WhatsApp have no email to
  match and stay; the privacy page keeps the "escribinos" path for them.
  One audit line is logged per deletion (user id + row counts, no PII).
  The privacy page links here and keeps the founder contact as an
  alternative.
