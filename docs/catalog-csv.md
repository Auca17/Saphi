# Catalog CSV format (`import_plants`)

The founder fills the catalog from a spreadsheet exported as UTF-8 CSV and
imports it with:

```bash
uv run python manage.py import_plants plants.csv            # write
uv run python manage.py import_plants plants.csv --dry-run  # validate only
```

## Rules

- **One row per species.** `scientific_name` is required on every row and is
  the identity of the plant: running the command again on the same file never
  creates duplicates, it updates the existing row (lookup is
  case-insensitive).
- **Empty cells never erase data.** On update, an empty cell leaves the
  stored value untouched; on create, the model default applies.
- **On create, all required columns must have a value** (see table). If any
  is missing the row is skipped and reported.
- **Bad rows don't stop the import.** Each bad row is reported on stderr as
  `fila <n> (<scientific_name>): <reason>` and the rest continues. The summary
  on stdout counts created/updated/error rows.
- Fatal errors (missing file, empty file, unknown column names) abort with a
  `CommandError` before anything is written. Column names must be exactly
  the ones below (a typo like `waterr` fails fast).

## Columns

| Column | Type | Required on create | Notes |
|---|---|---|---|
| `scientific_name` | text | **always** | e.g. `Lavandula angustifolia`. Unique. |
| `name` | text | yes | Common name in Spanish (`Lavanda`). |
| `name_en` | text | no | English common name. |
| `slug` | text | no | URL slug; generated from `name` if empty. |
| `family` | text | yes | Botanical family (`Lamiaceae`). |
| `kind` | choice | yes | `garden` or `harvest`. |
| `g` | choice | no | Spanish gender `m`/`f` for copy (default `m`). |
| `height_cm_min`, `height_cm_max` | int | yes | Adult height range. |
| `spread_x_cm_min`, `spread_x_cm_max` | int | yes | Adult width range. |
| `spread_y_cm_min`, `spread_y_cm_max` | int | yes | Adult length range. |
| `spacing_cm` | int | yes | Marco de plantación. |
| `sun` | choice | yes | `full`, `partial`, `shade`. |
| `water` | int 1–10 | yes | Water need. |
| `ph_min`, `ph_max` | decimal | yes | Soil pH range (e.g. `6.0`). |
| `lifecycle` | choice | yes | `annual`, `biennial`, `perennial`, `shrub`, `grass`, `climber`, `tree`. |
| `sowing_months` | `;`-list | no | Southern hemisphere, `1`–`12` (`8;9;10`). |
| `days_to_harvest_min`, `days_to_harvest_max` | int | no | Edible crops. |
| `default_count` | int | no | Plants usually sown together. |
| `rarity` | int | no | Collection weight (default 1). |
| `color` | `#RRGGBB` | yes | Footprint color. |
| `emoji` | text | no | Harvest-sheet emoji. |
| `traits` | `;`-list | no | `lowFruit`, `heatBolt`, `frostTender`, `softLeaf`. |
| `invasive`, `invasive_ar`, `allelopathic`, `pollinator`, `native` | bool | no | `1/true/si/sí/yes/x` = true; `0/false/no` = false. |
| `root_type` | choice | no | `pivotante`, `fasciculada`, `rizoma`, `bulbo`, `tuberosa`. |
| `root_depth_cm_min`, `root_depth_cm_max` | int | no | Root depth range. |
| `root_spread_cm_min`, `root_spread_cm_max` | int | no | Root lateral range. |

## Example

```csv
scientific_name,name,family,kind,height_cm_min,height_cm_max,spread_x_cm_min,spread_x_cm_max,spread_y_cm_min,spread_y_cm_max,spacing_cm,sun,water,ph_min,ph_max,lifecycle,color,sowing_months,root_type,root_depth_cm_min,root_depth_cm_max
Atriplex hortensis,Quelité,Amaranthaceae,harvest,80,120,45,60,45,60,45,full,5,6.0,7.5,annual,#7A9A4E,3;4;5,fasciculada,20,40
Lavandula angustifolia,,,,,,,,,,,3,,,,,,,,
```

The second row only lowers the recorded water need of the seeded lavanda —
every empty cell keeps the stored value.

## After importing

```bash
uv run python manage.py import_plants plants.csv --dry-run  # fix reported rows first
uv run python manage.py import_plants plants.csv
```

Rows that were skipped stay exactly as they were (nothing is half-written:
each row is applied atomically once it parses cleanly).
