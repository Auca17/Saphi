# Motion inventory

Every animation ships as CSS (keyframes or a play-state gate); there are
no JS animation loops. Everything below animates only `transform`,
`opacity`, or `stroke-dashoffset` — compositor/paint properties, no
layout — which `tests/test_motion_css.py` enforces. All motion stops
under `prefers-reduced-motion: reduce` (global rule in `app.css`, plus a
per-SVG guard inside the generated `<style>` blocks).

Target device: a mid-range Android at 375 px — durations stay short,
loops are few, and offscreen work is paused.

## Plant SVGs (all species, everywhere art is inlined)

Generated inline by `saphi_art/render.py::_wind_style`; periods/phases
derive deterministically from `crc32(species_key)` so neighbouring plants
never move in sync.

| Name | Where | Duration / easing | Why |
| --- | --- | --- | --- |
| Sway `a{k}` | `.w{k}` group: the whole drawing | 3.6–5.1 s, `ease-in-out`, `alternate`, ±1.4–1.6° | Ambient life; reads as a gentle breeze |
| Head lag `b{k}` | `.v{k}` groups: flower/umbel/fruit clusters and tree canopies | same period as `a{k}`, `ease-in-out`, `alternate`, ±2.1–2.5°, delay = sway −0.5 s | Secondary motion: heads trail the stem like real wind |
| Gust `g{k}` | `.g{k}` group wrapping the drawing | 8–14 s per species, `ease-in-out`, brief +3.2° push then settle | An occasional gust so it feels like weather, not a metronome |

## Growth strip (`growth_strip_svg`, plant sheet)

| Name | Where | Duration / easing | Why |
| --- | --- | --- | --- |
| `cellIn` | `.strip-cell` (each stage) | .4 s `ease-out`, fade + 8 px rise, staggered `90 ms` per stage | Left-to-right reveal when the sheet opens; reads as growth over time |
| `stripOn` | `.strip-on` (current-stage pill) | .5 s `ease-out`, 0.3 s delay, scale .6→1 + fade | Draws the eye to "where the plant is now" after the reveal |

## Sandbox (`static/css/sandbox.css` + `static/js/sandbox.js`)

| Name | Where | Duration / easing | Why |
| --- | --- | --- | --- |
| `settle` | `.pl.settle .pl-b`, origin at the base | .32 s `ease-out`, scale 1.09 → squash 1.07/.90 → rebound .99/1.02 → 1 | Weight: the plant lands instead of teleporting |
| `puffDot` + `puffRing` | `.pl.settle .puff .pd` — 7 soil-colored specks at the base + `.puff-ring` ellipse at the footprint edge | .45 s `ease-out` `forwards`, 0–60 ms stagger, fade + per-speck `--dx`/`--dy` outward drift; ring .5 s, scale .45→1.6 + fade | A visible soil puff and shockwave sell the drop; emitted once per real drop (`settleAt` re-emits with negative delays if the PATCH redraw lands mid-flight, so it plays once and isn't cut) |
| `badgePop` | `.pl .flag-badge.pop` — badge rides the footprint's top-right edge, pushed outside it | .3 s `var(--ease)`, scale .3→1.18→1 + fade, `backwards` | "This plant needs attention" — pops once per new flag (JS keeps a `uid:severity` seen-set so redraws don't replay it); label rows treat badge boxes as obstacles |
| `badgeBye` + `sparkIn`/`sparkRing` | `.pl .resolved` at the badge spot | .22 s `ease-in` shrink-away + .85 s check pop with a fading ring | A cleared flag gets a small positive cue; JS diffs `flagMap` before/after each mutation (`resolvedUids`, emitted once) |
| `.pl.lift` + `.drag-ring` | lifted marker + dashed ring under `.lbl-layer` | transition .12 s; live `cx`/`cy` per pointermove, no keyframes | Picking up a plant reads as lifting (scale 1.04 + shadow); the dashed ring keeps the real adult footprint following the finger |
| `plantIn` | `.pl.planted .pl-b` | .4 s `var(--ease)`, scale .06→1.06→1 + fade | A plant added from the catalog sheet "plants itself" at the free spot; skipped under reduced motion |
| `breathe` | `.pl .breathe` — a second ellipse 4 px outside a flagged plant's footprint | 3.2 s `ease-in-out` infinite, scale 1→1.07→1 with opacity .12→.4 | A quiet living pulse marking plants that need attention (emitted only when the plant has an open issue flag) |
| `pairIn` | `.pair-clip` — a `clipPath` rect over each new pair-relation line | .45 s `var(--ease)` `backwards`, scaleX 0→1 along the A→B segment, staggered 70 ms per pair | A new pair line "draws itself" once like a pencil stroke (JS keeps an `a:b:sev` seen-set so redraws don't replay it; skipped under reduced motion) |
| shade sweep | `.shade` ellipses in `.shade-layer` | no keyframes — `updateShade(hour)` rewrites cx/cy/rx/ry/rotation per 90 ms tick while the sun sheet is open (6:00→19:00 over 9 s) | Shadows stretch and rotate with the solar hour so the shade map reads as time passing; rests at noon when the sheet closes |
| sun arc | `.sun-arc` + `#sun-hour` slider in the Sol sheet | `sunUi(h)` moves the dot along the arc and rewrites the HH:MM label — driven by the sweep and by the slider (first scrub stops the sweep and turns shadows on) | The sun's path is something the beginner can grab and drag |
| `rootreveal` | `.roots.reveal .rt-clip` — a per-plant `clipPath` rect over the root zone | .7 s `var(--ease)` `both`, scaleY 0→1 from the soil line, staggered 70 ms per plant | Roots grow downward progressively (clip reveal, transform-only; `stroke-dashoffset` is also whitelisted in the guard for root strokes). Under reduced motion `.reveal` is removed, so clips stay fully open |
| camera tilt | `#stage` on `switchView` (rail "Ver raíces" toggle) | WAAPI, no keyframes — out `perspective(1000px) rotateX(0→-68°)` .24 s `ease-in`, in `rotateX(36°→0)` .28 s `ease-out`, both hinged at `50% 100%` | The bed tips away and the soil cross-section swings up — the camera dips to the roots. Cross-fade fallback where `preserve-3d`/WAAPI is missing; instant swap under reduced motion |
| water drop | `.water-drop` circle appended to the tapped `.rt` column | WAAPI translateY 0→root-zone length, 400–720 ms `cubic-bezier(.5,.05,.9,.5)` with a fade tail | Tapping a root column sends water down to the roots; skipped under reduced motion |
| sheet drag | `.grab` handle on `#sheet` + `#share-sheet` | no keyframes — pointer-driven `translateY(dy)` while `.dragging` kills the transition, release snaps to `.full` (84 %), back to peek, or past the dismiss threshold to the normal close | Bottom sheets feel native: pull down to dismiss, pull up for the tall snap point |
| `tipIn` + `undoRewind` | `.tool-tip` on `.tools`; `#undo-btn.rewinding .ic` | .15 s pop beside the button; .5 s icon counter-rotation while the undo request flies | Long-press (~520 ms) names a rail tool (touch has no hover); undo reads as rewinding |
| `follow`, `soildrop` | sheet / roots view | transform/opacity | Pre-existing sheet and roots-view entrances |

## Catalog list (`app.css` + `static/js/catalog.js`)

Not a keyframe — a **gate**. Row art carries the normal wind CSS but is
paused by default (`animation-play-state: paused` on `.cat-art`). The
sway runs only while the row is `:hover`, `:focus-within`, or in view:
`static/js/catalog.js` toggles `.live` via IntersectionObserver
(threshold 0.15) and re-attaches after htmx swaps `#catalogo-lista` on
search. Scrolling a 23-species list therefore animates a handful of
thumbs, not all of them — battery-friendly.

## Press feedback and chrome (pre-existing)

`:active` scale .96 on tappables, `.pl.lift` raise on drag, popover and
scrim fades — all transform/opacity transitions, all under the global
reduced-motion rule.
