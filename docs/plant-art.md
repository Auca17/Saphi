# Plant art — descriptor format and architecture

Saphi draws every plant procedurally: no image files, no JS. The founder's
requirement is that a beginner **can never confuse two species at a glance**,
so identity is driven by data, and a test enforces it.

## Pieces

| Layer | Where | What it does |
|---|---|---|
| Descriptors | `saphi_art/descriptors.py` | One `Species` entry per species — **data only** |
| Parts | `saphi_art/parts.py` | Leaf, flower and fruit shapes |
| Skeletons | `saphi_art/archetypes.py` | Body layout per archetype and growth stage |
| SVG API | `saphi_art/render.py` | `plant_svg(key, stage, size=96)` |
| Sheets | `saphi_art/sheets.py` | `growth_strip_svg(key)`, `root_svg(key, stage)` |
| Scenes | `saphi_art/scene.py` | `patio_scene_svg()`, `scale_grid_svg()`, `sow_strip_svg()` (landing art) |
| Django | `apps/art/` | Template tags + the staff gallery `/arte/` |

`saphi_art/` is pure Python: it never imports Django, so it stays testable
and reusable outside the web app.

## API

```python
from saphi_art import plant_svg, growth_strip_svg, root_svg

plant_svg("lavandula-angustifolia", "flor")  # 96 px wide SVG string
plant_svg("zea-mays", "brote", size=48)
growth_strip_svg("solanum-lycopersicum")  # 4 stages + ES labels
root_svg("daucus-carota", "fruto")  # root under the soil line
patio_scene_svg()  # landing hero: 5 species, wind, roots below the soil
scale_grid_svg()  # benefit figure: to-scale grid + plant footprints
sow_strip_svg()  # benefit figure: brote -> cosecha in 3 cells
```

In templates:

```django
{% load art_tags %}
{% plant_art plant.art_key "flor" %}
{% plant_art "zea-mays" "brote" size=48 %}
{% growth_strip plant.art_key %}
{% plant_roots plant.art_key %}
```

Stages: `brote` → `crecimiento` → `flor` → `fruto`. For edibles the last
stage renders the harvest ("Cosecha"); for non-fruiting ornamentals it
renders the mature/seed form ("Madurez").

Species keys are slugs of the scientific name (`salvia-rosmarinus`,
`fragaria-x-ananassa`).

## Adding a species (target catalog: 150)

Append one entry to `SPECIES` in `descriptors.py`. No code changes needed;
the archetype + shapes do the drawing.

```python
_sp(
    "persea-americana",  # slug of the scientific name
    "Palta",  # common name (es)
    "Persea americana",  # scientific name
    archetype="tree",
    leaf_shape="lanceolate",
    leaf_color="#3E6B45",
    flower_shape="none",
    fruit_shape="round",
    fruit_color="#2E4A2E",
    root_type="taproot",
    root_depth=100,
    root_spread=150,
    habit="canopy",
    height_ratio=1.1,
    edible=True,
    signature="dark glossy canopy with green paltas hanging",
)
```

### Fields

| Field | Values | Effect |
|---|---|---|
| `archetype` | `tree`, `shrub`, `perennial`, `climber`, `grass`, `bulb-strap`, `veg-leaf`, `veg-bush`, `veg-vine`, `veg-root`, `aromatic`, `tall-crop` | The skeleton (trunk, stems, rosette, vine…) |
| `leaf_shape` | `needle`, `linear`, `lanceolate`, `ovate`, `ovate-serrate`, `round`, `lobed`, `pinnate`, `trifoliate`, `strap`, `feathery` | Leaf drawing |
| `leaf_color` | `#RRGGBB` | Leaf fill |
| `flower_shape` | `none`, `spike`, `whorl`, `umbel`, `globe`, `mophead`, `cup`, `trumpet`, `star`, `complex`, `pea`, `curved-spike`, `raceme`, `plume`, `tassel` | Flor-stage inflorescence |
| `flower_color` | `#RRGGBB` | Flower fill |
| `fruit_shape` | `none`, `round`, `blocky`, `elongated`, `ear`, `pod`, `berry`, `capsule`, `dry-spike`, `bulb-shoulder`, `root-shoulder`, `runner` | Final-stage marker |
| `fruit_color` | `#RRGGBB` | Fruit fill |
| `root_type` | `taproot`, `fibrous`, `rhizome`, `bulb`, `tuberous` | Root cross-section |
| `root_color` | `#RRGGBB` | Root fill (e.g. carrot orange) |
| `root_depth`, `root_spread` | cm | Scales the root drawing |
| `habit` | `upright`, `cushion`, `creeping`, `twinning`, `rosette`, `clump`, `canopy` | Growth posture within the archetype |
| `height_ratio` | ~0.35–1.4 | Taller/shorter than the archetype norm |
| `edible` | bool | Final stage is "Cosecha" vs "Madurez" |
| `sprout` | `needle-pair`, `strap`, `strap-clump`, `blade`, `thread-tuft`, `kidney`, `oval`, `narrow-true`, `feathery`, `rosette`, `pair`, `square-pair`, `tendril`, `twig`, `trifoliate` | Seedling silhouette at `brote` |
| `crown` | `round`, `spread`, `airy` | Crown silhouette for `tree` archetypes |
| `signature` | text | The detail that makes it unmistakable |

### Distinguishability rule (enforced by test)

`tests/test_descriptors.py` checks that **every pair of species differs in
at least 2 visible features** (archetype, leaf shape/color, flower
shape/color, fruit shape/color, habit, sprout, crown) and that rendered
SVGs differ with the `<title>` stripped. If you add a species that is too
close to another, the suite fails and names the pair — pick another
shape, color or habit.

`CONFUSABLE_GROUPS` in `descriptors.py` lists the species a beginner could
mix up (lavanda/salvia/romero, the three trees, albahaca/menta,
tomate/zapallito/morrón, hinojo/zanahoria). The gallery renders each group
side by side under "Pares parecidos".

### Silhouette test (visual, not just descriptors)

Descriptors can differ while the drawings still read alike, so
`tests/test_silhouettes.py` renders the real SVG output through
`saphi_art/raster.py` — a small pure-Python rasterizer (path tokenizer,
transform stack, scanline fill, stroke polygonization; no Pillow, no
system libs) — into a coarse ink mask, then asserts every pair inside
each confusable group has **IoU < 0.5** at `flor` and the final stage.
It also asserts each adult drawing inks a minimum area and height so no
species regresses to a sparse "dot".

## Theming, wind, accessibility

- Structure (stems, soil, ground) uses the app's CSS custom properties
  (`var(--forest)`, `var(--soil)`, `var(--bed-edge)`…) so day/night tokens
  apply automatically. Species colors are botanical hex on purpose.
- Wind is CSS-only: a ±1.5° rotate around the stem base, a phase-shifted
  twin animation on the bloom/crown group so heads trail the stems
  (secondary motion), and an occasional stronger gust on a ~8–14 s
  per-species period. All phases/durations derive deterministically from
  `crc32(key)` so plants never sway in sync. Disabled under
  `prefers-reduced-motion`.
- Every SVG carries `role="img"` + `<title>` in Spanish.
- Target payload: `< 4 KB` per plant (test-enforced), no external assets.
  Species whose signature detail needs more ink are allow-listed up to
  `6 KB` in `test_small_payload` (currently: erythrina, fragaria,
  gleditsia, mentha, ocimum, phaseolus, robinia, both salvias, solanum).

## Gallery

`/arte/` (staff only) renders the contact sheet: all species × all stages
with names and localized stage labels (brote, crecimiento, flor,
cosecha/madurez), a "Pares parecidos" section showing each confusable
group side by side at flor and its final stage, plus the roots row. Use
it to review new species visually.

## Option B — kept in reserve, NOT built

A Three.js 3D plant/root viewer was evaluated and **rejected for now**;
the founder chose the 2D cross-section and keeps 3D only as a fallback.

Estimated cost if ever revisited:

- ~600 KB minified (three + a scene) vs `< 4 KB` per SVG — against the
  "first load < 3 s on 4G" budget for mid-range Android phones.
- Continuous WebGL rendering for the "60 fps with 200 plants" sandbox
  requirement means per-frame rasterization and battery drain on the exact
  devices our users carry; SVG/CSS animates compositor-side.
- A second asset pipeline (3D models per species or generative geometry)
  instead of a flat descriptor table that anyone can extend.
- Accessibility: an SVG `<title>` reads natively; a WebGL canvas needs a
  parallel accessible description anyway.

Reopen only if the founder wants interactive soil inspection or richer
onboarding visuals and is willing to spend the payload and battery budget.
