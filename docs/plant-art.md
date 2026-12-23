# Plant art — descriptor format and architecture

Saphi draws every plant procedurally: no image files, no JS. The founder's
requirement is that a beginner **can never confuse two species at a glance**,
so identity is driven by data, and a test enforces it.

## Pieces

| Layer | Where | What it does |
|---|---|---|
| Descriptors | `saphi_art/descriptors.py` | One `Species` entry per species — **data only** |
| Ink toolkit | `saphi_art/ink.py` | Two-tone leaves, crowns, merged paths, half-unit grid output |
| Parts | `saphi_art/parts.py` | Transform-based leaf/flower/fruit shapes (top view, carrot fronds, rosemary flowers) |
| Bodies | `saphi_art/archetypes.py` | One drawer per archetype (and per star species) and growth stage |
| Bodies (AR) | `saphi_art/species_ar.py` | Per-species drawers for the Cuyo/NOA extension (`DRAW_KEY`), new sprouts and tree crowns |
| SVG API | `saphi_art/render.py` | `plant_svg(key, stage, size=96)`, `plant_thumb_svg(key, stage, size=80)` |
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
plant_thumb_svg("ocimum-basilicum", "fruto")  # 80 px square cropped to the plant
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
{% plant_art plant.art_key plant.art_stage 80 crop=True %}  {# catalog rows, sheet hero #}
{% growth_strip plant.art_key %}
{% plant_roots plant.art_key %}
```

Stages: `brote` → `crecimiento` → `flor` → `fruto`. For edibles the last
stage renders the harvest ("Cosecha"); for non-fruiting ornamentals it
renders the mature/seed form ("Madurez").

Species keys are slugs of the scientific name (`salvia-rosmarinus`,
`fragaria-x-ananassa`).

## Art direction (v2)

The bar: every plant is recognizable **without its name** at 64-80 px and
still holds up at 240 px. Flat, warm, crisp: a calm garden notebook, not
clip-art filler. References studied (techniques only, nothing vendored):
Microsoft Fluent Emoji *Flat* plants (MIT) for chunky two-tone silhouettes
with no outlines; Runions, Lane and Prusinkiewicz, *Modeling Trees with a
Space Colonization Algorithm* (2007) for crowns as clustered masses; and
Prusinkiewicz and Lindenmayer, *The Algorithmic Beauty of Plants* (1990)
for phyllotaxis (golden-angle packing of florets and crown lumps) and
inflorescence architecture (raceme, umbel, spike).

**Light and shading.** Light comes from the upper left. Each leaf is a
base fill plus its far-from-light half in a shade tone (`ink.shade`, a mix
toward deep green-blue); crowns and spheres are a shade disk with a lit
disk nudged up-left, so a crescent of shade stays on the lower right.
Tints (`ink.tint`, a mix toward warm cream) are used sparingly: leaf
glints on crowns, fruit highlights. No strokes around shapes.

**Palette.** Paints come from the descriptor (`leaf_color`,
`flower_color`, `fruit_color`); `Pal` derives shade/tint/stem tones from
them. `accent` mirrors the catalog swatch. Species of the same archetype
must have dominant colors at least 20 RGB units apart (enforced by
`tests/test_art_v2.py`). Wood is one warm brown family (`ink.WOOD*`), the
ground stays on theme tokens so light/dark both work.

**Stage grammar.** Each stage is a different silhouette, not the previous
one with dots added:

| Stage | Herbs / vegetables | Trees |
|---|---|---|
| `brote` | cotyledons or first true leaves, 20-35 units tall | a woody twig with two species leaves |
| `crecimiento` | the real leaf form and habit at about half to two thirds size, no flowers | a sapling ("joven") on a nursery stake: ceibo low and leaning, acacia negra a tall whip with tiers, acacia blanca a whip with pinnate leaves |
| `flor` | the full adult in bloom | the adult crown in bloom |
| `fruto` | harvest (Cosecha) or seed heads / dry spikes (Madurez) | the adult with pods |

**Signatures.** Tomato on a tied stake with flower and fruit trusses;
lavender spikes over a grey needle cushion; agapanto umbel on a bare
scape over arching straps; ceibo with a twisted trunk, umbrella crown and
crests of red flowers; acacia negra with thorns and layered fine tiers;
acacia blanca with a tall oval crown and hanging white racemes;
mburucuyá on a trellis; chaucha on a cane; hortensia domes nested in big
serrated leaves; lettuce as a ruffled head at harvest.

**Builds.** The second nursery round (`species_vivero.py`) does not give each
plant its own skeleton. `FORMS` holds one row per plant: a build (bush, mound,
blades, creeping, indoor tree...) plus the parts that tell it apart: leaf
outline, second leaf colour, flower head and height. A new shelf plant is
usually one row there, one in `descriptors_vivero.py` and one in
`topview_vivero.py`.

**Byte budget.** Fills are merged per paint and re-emitted on a half-unit
integer grid inside a `scale(.5)` group (`ink.compact`); strokes stay in
viewBox units so every rasterizer agrees on their width. Most species
stay under 4 KB per SVG, the detailed ones under 6 KB.

**Catalog.** Lists use `plant_thumb_svg` at 80 px: a square viewBox
cropped to the drawing's bounds, at `Plant.art_stage` (harvest species at
harvest, garden species in bloom). Contact sheet of every plant and stage:
`docs/screenshots/plant-art-v3/all-stages.png` (v2 sheet kept for history).

## Argentine extension (v3)

Nineteen species common in Cuyo and NOA gardens (data and sources:
`apps/catalog/seed_data_ar.py`, `docs/plants-sources.md`). Each has its own
drawer in `saphi_art/species_ar.py`, chosen by key before the archetype
dispatch, because a recolored archetype would break the "never confuse
two plants" rule:

| Species | Signature |
|---|---|
| Jarilla | vase of thin dark stems, tiny paired olive leaflets, yellow stars, woolly fruit |
| Retamo | leafless broom of bright green upright rods |
| Zampa | dense silver mound, cream fruiting bracts |
| Algarrobo | short leaning trunk, flat parasol crown, catkins, straw pods |
| Chañar | slim green peeling trunks, small open crown, orange drupes |
| Aguaribay | gnarled trunk, weeping curtains, pink peppercorn bunches |
| Palo borracho | prickly green bottle trunk, pink flowers, white floss |
| Cardón | ribbed candelabra column, white flowers on top |
| Tuna | stacked oval pads, yellow cups, red tunas on the rims |
| Verbena | low creeping mat, flat lilac clusters |
| Salvia nativa | rounded grey-green subshrub, small blue flowers |
| Ají | tall narrow bush, slim orange chilies |
| Berenjena | low wide big-leaved bush, purple stars, glossy eggplants |
| Zapallo | runner trailing to one side, big ribbed pumpkin |
| Acelga | upright glossy dark leaves on white ribs |
| Perejil | dome of thin stalks tipped with flat toothed leaflets |
| Orégano | low mound of small round leaves, pink corymbs |
| Tomillo | tiny woody grey dome (young: a low mat), pale pink dusting |
| Ciboulette | dense clump of thin quills, pink pompoms |

New descriptor values: archetype `cactus`; leaf shapes `succulent`
(column) and `pad`; crowns `parasol`, `clump`, `weeping`, `bottle`;
sprouts `needle-tuft` (lavender, so it no longer copies rosemary's needle
pair), `cactus-nub`, `pad`. The plan view (`topview._TOP_KIND`) gives the
new look-alikes their own symbols: `column`, `pads`, `vase`, `broom`,
`clumps`, `bigleaf`, `runner`, `dotmat`, `sprigs`, `spikes`.

`CONFUSABLE_GROUPS` gained the new look-alikes (morrón/ají/berenjena,
zapallito/zapallo, jarilla/retamo/zampa, acacia negra/algarrobo/chañar,
menta/orégano, lavanda/tomillo, cebolla/ciboulette, the two salvias,
cardón/tuna, perejil with zanahoria/hinojo), so the side-view and plan-view
silhouette tests (IoU < 0.5) cover them. `tests/test_art_v3.py` checks that
every catalog plant has art, no new drawing is a recolor of another
(IoU < 0.9 from crecimiento on) and pins the review follow-ups below.

Review follow-ups fixed in v3: romero and lavanda brotes now differ
(woody stem vs low silvery tuft); acacia blanca racemes are slim pendant
tassels on a green rachis instead of nine fat white clusters.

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
| `archetype` | `tree`, `shrub`, `perennial`, `climber`, `grass`, `bulb-strap`, `veg-leaf`, `veg-bush`, `veg-vine`, `veg-root`, `aromatic`, `tall-crop`, `cactus` | The skeleton (trunk, stems, rosette, vine…) |
| `leaf_shape` | `needle`, `linear`, `lanceolate`, `ovate`, `ovate-serrate`, `round`, `lobed`, `pinnate`, `trifoliate`, `strap`, `feathery`, `succulent`, `pad` | Leaf drawing |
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
| `sprout` | `needle-pair`, `strap`, `strap-clump`, `blade`, `thread-tuft`, `kidney`, `oval`, `narrow-true`, `feathery`, `rosette`, `pair`, `square-pair`, `tendril`, `twig`, `trifoliate`, `needle-tuft`, `cactus-nub`, `pad` | Seedling silhouette at `brote` |
| `crown` | `round`, `spread`, `airy`, `parasol`, `clump`, `weeping`, `bottle` | Crown silhouette for `tree` archetypes |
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
- Target payload: `< 4 KB` per plant (test-enforced, every v3 species fits), no external assets.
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
