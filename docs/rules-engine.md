# The rule engine (`saphi_rules/`)

Pure-Python port of the prototype's sandbox rules. The package has **no Django
imports** (verified by `saphi_rules/tests/test_no_django.py`); the Django side
lives in `apps/catalog/rules_adapter.py`.

Source of truth: `prototype/saphi-prototype.html` — `computeIssues`,
`gapBetween`, `rAt`, `shade`, `noonElevation`, `shadowLen`, `freeSoil`,
`findFreeSpot`, `snap`, `clamp`, plus the copy helpers `art`/`gx`/`the`/`The`/
`dec`. Messages are reproduced character-for-character, including JS number
quirks (see "Faithful quirks" below).

## Data model (frozen dataclasses, `saphi_rules/types.py`)

| Type | Fields | Prototype counterpart |
|---|---|---|
| `PlantSpec` | `id`, `name`, `gender`, sizes `height_cm`/`spread_x_cm`/`spread_y_cm`, `sun`, `ph_min`/`ph_max`, flags (`invasive`, `invasive_ar`, `allelopathic`, `pollinator`, `native`), `traits`, catalog extras | `CATALOG[pid]` |
| `Placement` | `id`, `plant`, `x_cm`, `y_cm`, optional overrides (`spread_x_cm`, `spread_y_cm`, `height_cm`), `pot_diameter_cm`, `count`, `planted_at` | `P(pid, x, y)` entries (`sx`, `sy`, `h`, `pot`, `count`, `planted`) |
| `Space` | `width_cm`, `length_cm`, `placements`, `cell_size_cm`, `depth_cm`, `orientation_deg`, `latitude`, `hemisphere`, `season`, `today`, `soil_ph`, `name`, `kind` | `space` (`w`, `l`, `cell`, `depth`) + `state.location`/`state.season`/`soilPH()` |
| `PairSpec` | `a_id`, `b_id`, `kind`, `reason`, `confidence` | `RELATIONS` row |
| `Issue` | `kind`, `severity`, `placement_ids`, `confidence`, `type_label`, `message_key`, `params`, `message`, `fix` | issue dict (`sev`, `type`, `conf`, `text`, `fix`, `a`, `b`) |

`Placement` sizes are `None` = "use the plant default", matching how the
prototype copies `c.sx`/`c.sy`/`c.h` at placement time and lets the user
override them later.

## Rules (emission order, identical to the prototype)

Single-plant pass, then every unordered pair (i < j) in placement order.

| # | kind | type label | Severity | Confidence | Condition | Message (es-AR) | Fix |
|---|---|---|---|---|---|---|---|
| 1 | `invasive_ar` | Invasora en Argentina | crit | Documentado | `plant.invasive_ar` — **not** waived by pots | "El/La X se dispersa sola por semillas y rebrotes, y desplaza a las especies nativas. Mejor elegí una alternativa no invasora, como un ceibo." | — |
| 2 | `alkaline_soil` | Suelo alcalino | warn | Estimado | `space.soil_ph` known, plant in ground, `ph_max < 6.6` (only acid-lovers) | "Tu suelo probable es alcalino (pH {soil}) y el/la X prefiere pH {min}–{max}. Ponel{o/a} en maceta con sustrato ácido." | the plant |
| 3 | `crowding` | Muy juntas | crit | Medido | `gap < -2` (canopies overlap > 2 cm at maturity) | "El/La A y el/la B se pisan {n} cm cuando crecen del todo. Separalas un poco más: van a crecer hasta ese tamaño." (diverges from the prototype, see below) | — |
| 4 | `invasive` | Invasora | crit | Documentado | either plant `invasive`, `gap < 60`, different species, invader not potted | "El/La X se expande con estolones bajo tierra y puede invadir el/la Y. Plantal{o/a} en maceta o detrás de una barrera de raíces." | the invader |
| 5 | `competition` | Competencia | warn | Tradicional | either `allelopathic`, `gap < 30`, different species, neither potted | "El/La X frena el crecimiento de las plantas cercanas, como el/la Y. Dale su propio rincón o una maceta." | the allelopath |
| 6 | `soil_ph` | pH del suelo | warn | Documentado | disjoint pH ranges, `gap < 80`, neither potted | "El/La A prefiere pH {min}–{max} y el/la B prefiere {min}–{max}. Necesitan tierras distintas, o una de las dos en maceta con su propia mezcla." | the smaller plant (tie → A) |
| 7 | `good_neighbors` / `bad_neighbors` | Buenos/Malos vecinos | good / warn | from relation | pair in `relations`, `gap < 60` | the relation's `reason`, verbatim | — |
| 8 | `shade` | Sombra | warn | Estimado | shaded plant needs `sun == "full"`, `T.h >= S.h * 1.5`, S is on the shadow side of T, lateral overlap `< T.sx/2 + S.sx/4`, edge distance `< shadow_len(T.h)` | "Al mediodía {hoy/en pleno invierno/en pleno verano}, el/la T ({h} cm) da {len} cm de sombra sobre el/la S, que necesita sol pleno. Corré una de las dos: las plantas altas van del lado {sur/norte}." | — |

demo-v5 rules with no prototype counterpart (`NEW_KINDS` in
`saphi_rules/tests/test_parity.py`; they must stay silent on the prototype's
seeded spaces):

| kind | type label | Severity | Confidence | Condition | Message (es-AR) |
|---|---|---|---|---|---|
| `undersized` | Va a crecer | warn | Medido | per plant, in the ground, drawn more than 2 cm under the catalog adult size on either side (a row: only its short side) | "Dibujaste el/la X más chic{o/a} de lo que va a crecer: de adult{o/a} ocupa unos {sx} × {sy} cm. Volvé a su tamaño adulto para ver si le alcanza el lugar." |
| `row_crowded` | Fila apretada | warn | Medido | per plant with count > 1 and a catalog spacing: `count × spacing` > the long side + 2 cm | "Para {n} plantas de x hacen falta unos {need} cm de fila (una cada {spacing} cm) y dibujaste {long} cm. Alargá la fila o poné menos plantas." |
| `toxic_overhang` | Cuidado al cosechar | warn | Documentado | pair overlapping > 2 cm, one plant `toxic_people`, at least twice as tall, over a different `harvest` plant | "El/La T tiene partes tóxicas y su copa queda sobre el/la C: hojas o frutos pueden caer y mezclarse con la cosecha. Revisá bien lo que juntás o corré el/la C fuera de la copa." |

`undersized` and `row_crowded` are emitted right after rule 2 for each plant;
`toxic_overhang` right after `soil_ph` for each pair. The walnut reach rule
(`issues.allelopathy_reach`) now says it holds back growth, not that the food
turns toxic, and adds "no uses hojas de nogal como mantillo".

### Intentional divergences from the prototype

The prototype is frozen. Where the engine deliberately says something else,
the difference is listed in `INTENTIONAL_DIVERGENCES`
(`saphi_rules/tests/test_parity.py`): each entry rewrites the expected
prototype text, records why, and fails when no fixture uses it any more.

| id | Why |
|---|---|
| `crowding-no-shrink` | "o achicá su tamaño" invited shrinking a plant until the warning went away, while the real plant keeps growing (demo-v5 S5 fix 1). |

`gap` = `gapBetween`: center distance minus each ellipse's radius toward the
other (`rAt`); negative = overlap.

Pots: `roots_apart = A.pot or B.pot` waives rules 5 and 6. Rule 4 checks only
the *invader's* pot — a potted neighbor does not protect against a mint in
the ground (faithful to the prototype). Rules 3, 7, 8 ignore pots.

## Sun math (`saphi_rules/sun.py`)

- `hemisphere(space)`: sign of `latitude` when set, else the manual
  `hemisphere` field (prototype `hemi()`).
- `effective_latitude(space)`: `latitude`, else -34.6 (south) / 40.4 (north).
- `season_date(space)`: `today`, or the June/December 21 solstice for
  `winter`/`summer`, swapped per hemisphere (prototype `seasonDate()`).
- `noon_elevation(space)` = `clamp(90 - |lat - decl|, 5, 90)` with
  `decl = 23.44 * sin(2π(284 + day_of_year)/365)`.
- `shadow_len(h, space)` = `Math.round(h / tan(elevation))` cm.
- Southern hemisphere: noon sun comes from the north (the top edge), so
  shadows fall toward +y and "las plantas altas van del lado sur".

## Ground zones (`Space.zones`)

A space stays a rectangle; zones say what covers it. Kinds: `out` (not part of
the plot: cutting a corner makes an L), `build`, `pool`, `deck`, `path` and
`bed` (soil again, a planter on a patio). `round` turns the rectangle into its
inscribed ellipse. No zones means all soil, exactly as before.

- `zone_at` / `is_soil`: `out` always wins, else the zone drawn last.
- `terrain_area_m2` / `terrain_outline`: the plot without its cuts. The outline
  and `zone_at` are ported to `sandbox.js` and pinned by a node parity test.
- `free_soil` only counts soil; `find_free_spot` keeps a plant's whole box off
  pools and patios.
- Finding `no_soil` ("Sin tierra", crit): a plant centered on anything but soil.
  A pot may stand on `deck` or `path`, so there the fix is a pot.

## Helpers

- `free_soil(space)` → `FreeSoil(pct, area_m2)`: adaptive sampling grid,
  `cell = max(10, ceil(sqrt(w·l/20000)))`; a point is covered when inside any
  plant ellipse.
- `find_free_spot(space, sx, sy)` → `FreeSpot(x, y, ok)`: first grid point
  whose footprint does not overlap any plant, else the snapped center with
  `ok=False`.
- `snap`, `clamp`, `r_at`, `gap_between`, `gap_between_ax` — public, same
  semantics as the JS versions.

## Faithful quirks (intentional, not bugs)

- **IEEE-754 semantics**: JS never raises on division by zero. Two plants on
  the same point make `rAt` return `Infinity`, so `gap = -Infinity` and the
  crowding message literally reads "…se pisan Infinity cm…". `_js.py`
  reproduces `x/0 → ±Infinity`, `0/0 → NaN`, `Math.round` (half-up),
  `String(n)` (ints print without decimals, "Infinity"/"NaN").
- **`dec()`**: pH values render with a comma decimal ("7,8", "6" not "6.0").
- **Grammar helpers**: `el/la` article and `-o/-a` endings come from the
  plant's `gender` ("Plantala", "Ponelo").

## Extensions and known differences

- **`Space.orientation_deg`** (PRD's `north_angle_deg`): rotates the shade
  direction — the prototype always assumes the top edge faces north. At `0`
  the math reduces *exactly* to the prototype (`ahead = S.y - T.y`, lateral
  `|S.x - T.x|`); other values project the offset onto the rotated shadow
  axis and use the ellipse radius `rAt` along that axis and its perpendicular
  in place of the fixed `sy/2` / `sx/2 + sx/4` terms. No other rule uses it.
- **`relations` is a parameter** (`compute_issues(space, relations)`), not a
  global — the engine stays catalog-agnostic; `apps/catalog/rules_adapter.py`
  feeds it `PairRelation` rows.
- **`Space.today`** replaces the prototype's live clock so results are
  reproducible; defaults to `date.today()`.
- **Pair pruning for performance**: pairs whose axis separation provably
  exceeds every rule's reach (`max(80, shadow_len) + spreads`) are skipped
  before the expensive checks. Pure short-circuit — identical output; 200
  placements run in a few ms (spec target < 50 ms, see
  `tests/test_benchmark.py`, marked `slow`).
- **`count`, `planted_at`, `depth_cm`, `kind` are carried** on the dataclasses
  (the prototype stores them too) but no rule reads them — same as the JS.

- **Plants on the exact same spot**: the prototype divides by zero and prints
  "se pisan Infinity cm". The engine reports the mean-radius overlap instead
  (deliberate fix; seeded spaces never place two plants on one spot, so the
  parity fixtures are unaffected).

No other behavioral differences are known: the fixtures assert byte-identical
issue output for all four seeded spaces in all three seasons.

## Fixtures (ground truth)

`saphi_rules/tests/fixtures/` is generated — do not hand-edit:

```
node scripts/gen_rule_fixtures.mjs
```

The script slices the prototype's `<script>` right after the rules section,
injects a `return` exposing the internals, closes the IIFE, stubs the three
globals that run earlier (`document.documentElement`, `localStorage`,
`setInterval`), then calls the real `computeIssues`/`freeSoil`/`findFreeSpot`
on each `SEED` space × season. Placement uids are normalized to
`<space>-<n>`; `today` is recorded per fixture. `catalog.json` carries the
23 species and 6 pair relations verbatim.

Regenerating on a different date changes `today`-season shadow lengths by a
centimeter or so — expected.

## Previews (dev artifact)

`scripts/render_rules_preview.py` renders a fixture + real engine output to a
static HTML page (prototype tokens, light/dark); the PR screenshots are
headless-Chrome captures of it at 375 px under `docs/screenshots/`.
