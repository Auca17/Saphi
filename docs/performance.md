# Performance

Measured pass for the mid-range-Android / weak-data target. Every number
comes from a script committed under `scripts/` — re-run them instead of
trusting this file blindly.

## How to reproduce

- Server queries/time/bytes: `uv run python scripts/measure_queries.py`
  (test client + `CaptureQueriesContext` on the dev DB seeded by
  `dev_qa_seed`; `bytes` is the real wire size — gzip is negotiated).
- Query-count regression pins: `uv run pytest tests/test_query_counts.py`
- Wire (gzip/ETag/font-preload) pins: `uv run pytest tests/test_wire.py`
- Lighthouse mobile: `npx lighthouse http://127.0.0.1:8014/<path>`
  (prod mode: `DEBUG=False ... runserver` after `collectstatic`).
- Drag FPS: `uv run --with websocket-client python scripts/measure_drag.py --port 8014`
  (headless Chrome, 375 px, 4x CPU throttle, real pointer drag on the
  200-placement space).

## P1 — server queries and wall time

Median of 5 runs, dev DB, test client. `x200` = a 1200x1200 cm harvest
space with 200 placements (worst-case layout).

| endpoint | queries before | queries after | ms before | ms after |
|---|---|---|---|---|
| landing | 1 | 1 | 10.1 | 8.8 |
| landing /v/ | 2 | 2 | 24.6 | 11.4 |
| catalog | 2 | 2 | 13.2 | 5.6 |
| plant sheet | 4 | 4 | 9.4 | 4.1 |
| glossary | 2 | 2 | 22.3 | 8.8 |
| inicio | 9 | 9 | 23.2 | 16.7 |
| jardin | 5 | 3 | 3.5 | 2.5 |
| sandbox page | 51 | 7 | 64.2 | 14.2 |
| api state | 51 | 7 | 53.4 | 7.6 |
| api roots | 4 | 4 | 4.4 | 3.0 |
| perfil | 12 | 10 | 22.9 | 16.9 |
| logros | 241 | 15 | 201.1 | 43.2 |
| sandbox x200 | 811 | 7 | 1508.8 | 181.2 |
| api state x200 | 811 | 7 | 1333.6 | 143.8 |
| api roots x200 | 4 | 4 | 17.7 | 17.2 |
| api patch x200 | 612 | 10 | 1275.0 | 144.8 |

What was fixed:

- `to_rules_space` ran once per engine call (issues, stats, sun) and each
  placement lazy-loaded its `Plant`: ~3N queries per API call. Now one
  `select_related("plant")` prefetch is shared across all rule passes.
- `issue_objects()` returns raw rule issues for count-only consumers,
  skipping the per-issue `GlossLinker` glossary-term query.
- `activity_stats` collapsed 4 ORM round trips into 2 `aggregate()`s;
  `record_unlocks` went from N `get_or_create`s to one `values_list` +
  `bulk_create`; `_clean_spaces` prefetches placements once.
- `space_list` annotates `plant_count` instead of one COUNT per row.
- `free_soil`/`find_free_spot` (saphi_rules) hoisted per-plant geometry
  out of the sample x plant inner loop and added a bounding-box early
  reject — IEEE-identical results (parity tests unchanged), ~8x faster
  at 200 placements. This was the dominant CPU cost after the N+1 fix
  (2.4 s of 2.5 s in cProfile).
- Indexes reviewed: `Forecast(zone,date)`, `FunnelEvent(user,step)`,
  `RateLimitCounter.key/.expires_at`, `Signup.whatsapp/.email`,
  `PrecautionDone(user,key)` are all covered by unique constraints or
  `db_index`; Placement/Space lookups go through indexed FKs. No new
  indexes needed at current query shapes.

Regression pins: `tests/test_query_counts.py` caps max queries per page
(`django_assert_max_num_queries`), x200 endpoints included.

## P2 — wire

Verified with `DEBUG=False` + `collectstatic` on the dev server.

- Static files: `CompressedManifestStaticFilesStorage` + `brotli` now
  emit `.br` and `.gz` variants (272 each); hashed URLs serve
  `Cache-Control: max-age=315360000, public, immutable`.
- `GZipMiddleware` compresses HTML/JSON for Accept-Encoding clients
  (middleware only fires >200 bytes). HTML pages keep a per-request
  masked CSRF token, which is what makes BREACH extraction impractical;
  no other secrets are reflected in compressed bodies.
- `ConditionalGetMiddleware` emits ETags and answers 304 on
  deterministic JSON (`/api/espacios/<id>/`). HTML ETags are unique per
  request by design (masked token) — revalidation always misses there.

| endpoint | bytes before | bytes after (gzip) |
|---|---|---|
| landing | 70 324 | 12 681 |
| catalog | 105 374 | 11 858 |
| inicio | 24 133 | 5 456 |
| sandbox page | 75 985 | 10 869 |
| perfil | 105 940 | 12 670 |
| sandbox x200 | 192 312 | 14 216 |
| api state x200 | 176 093 | 9 988 |
| api patch x200 | 102 923 | 3 132 |

## P3 — Lighthouse (mobile emulation, prod-mode server)

| page | perf | FCP | LCP | TBT | CLS |
|---|---|---|---|---|---|
| landing | 1.00 | 0.9 s | 0.9 s | 0 ms | 0 |
| inicio | 1.00 | 0.9 s | 0.9 s | 0 ms | 0 |
| sandbox | 1.00 | 1.2 s | 1.2 s | 40 ms | 0 (was 0.084) |

- CLS fix: the first-run coach card is anchored to the bottom edge, so
  when `font-display:swap` reflowed its text the card's top edge moved —
  a real layout shift. The three latin faces used at first paint
  (Figtree 400/600, Bricolage Grotesque 650) are now `<link rel=preload>`
  so the swap never happens; latin-ext subsets stay lazy.
- PWA: manifest + maskable icons + registered `/sw.js` — installable.
  (Lighthouse 13 removed the PWA category; verified manually.)
- CSS stays as-is: three render-blocking stylesheets, all small
  (tokens 0.9 KB + fonts 0.5 KB + app 4.7 KB compressed) — measured fine,
  splitting critical CSS would not pay for its complexity.

## P4 — sandbox drag at 200 placements (4x CPU throttle, 375 px)

`measure_drag.py`: 3 real pointer drags, rAF frame gaps collected in-page.

- Move frames: median 16.7 ms (**60 fps**), p95 16.8 ms — the pointermove
  path only sets a `transform` on the dragged `<g>`, no re-render.
- Drop frames: median 16.7 ms, worst 150 ms — one hitch per drop from the
  full `drawSpace` SVG rebuild at 200 nodes. Acceptable now; incremental
  re-render on drop is a possible follow-up.
- Target was >= 55 fps median while dragging: met without code changes.

## S6 — page weight pass (Dec 2026)

Prod-mode server (`DEBUG=False`, `CompressedManifestStaticFilesStorage`,
`collectstatic`), demo data from `dev_qa_seed`; Lighthouse 12 mobile
(simulated slow 4G + 4x CPU). "KB" is every byte Lighthouse saw on a
cold first visit; "HTML" is the gzip document.

| page | score | LCP | CLS | requests | KB | HTML gzip |
|---|---|---|---|---|---|---|
| landing | 95 -> 96 | 2.72 -> 2.41 s | 0 | 17 -> 15 | 250 -> 218 | 61.7 (same) |
| catalog | 96 -> 96 | 2.58 -> 2.56 s | 0 | 19 -> 18 | 254 -> 234 | 60.9 (same) |
| plant sheet | 98 -> 99 | 2.26 -> 2.11 s | 0 | 17 -> 16 | 202 -> 174 | 12.5 (same) |
| inicio | 99 -> 99 | 2.12 -> 1.98 s | 0 | 14 -> 13 | 176 -> 156 | 8.7 (same) |
| jardin | 98 -> 99 | 2.27 -> 2.12 s | 0 | 17 -> 16 | 192 -> 172 | 5.6 (same) |
| sandbox (garden) | 78 -> 96 | 2.87 -> 2.61 s | 0.327 -> 0 | 21 | 281 -> 272 | 49.5 -> 20.8 |
| sandbox (harvest) | 78 -> 95 | 2.87 -> 2.88 s | 0.327 -> 0 | 21 | 295 -> 284 | 64.3 -> 19.5 |

What changed:

- Fonts: Figtree and Bricolage are variable fonts but each weight was a
  byte-identical copy under its own URL, so pages fetched the same font
  two or three times. One file per subset now (`tests/test_font_files.py`).
- Sandbox: the page embedded the drawings of every species the space can
  hold. Only placed species stay inline; the rest load after the page
  from `/api/marcadores/<kind>/?v=<content hash>` (about 53 KB gzip,
  cached for a year, so a cold visit still pays it once but every later
  plan page does not) (`apps/spaces/tests/test_marker_payload.py`).
- Inicio: the care pass re-read placements, shades, owner, glossary and
  pair table per space; a user with both example spaces drops from 27 to
  20 queries, the seeded demo from 35 to 28 (`test_inicio_with_spaces`).
- Sandbox CLS: the coach overlay sat inside `.view`, whose entrance
  transform made it the overlay's containing block (card jumped from the
  top to the bottom of the screen); and the toolbar under the empty stage
  jumped when the deferred module drew the plan
  (`tests/test_coach_layout.py`).

Still heavy, not changed here: inline plant art on the catalog list
(about 54 KB gzip) and the landing (the roots drawing ships twice,
narrow + wide, about 22 KB gzip); Bricolage at 77 KB (limiting its
weight axis would save about 12 KB); HTML is gzip, not brotli (brotli
would save 8-15 % but drops Django's gzip BREACH padding); the
`gloss` template tag still builds one glossary linker per context
(3 extra queries on inicio).

## Behavior pins

- `uv run pytest`: 1890 passed (baseline 1870 + 20 new pins).
- `scripts/measure_viewport.py` (320/375/414 px, light+dark): all OK,
  zero axe serious/critical.
- `scripts/check_offline.py`: all OK.
