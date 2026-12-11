# Testing Saphi

Two speeds: a fast pure-Python suite that runs everywhere, and a browser
suite that needs a local Chrome and is opt-in.

## Fast suite (default)

```bash
uv run pytest
```

Covers the Django app plus the visual-art guardrails:

- `tests/test_growth_progression.py` — every species grows visually:
  non-decreasing foliage ink and height from brote to flor (the flor to
  fruto/cosecha dip is intended — blooms give way to the harvest stage),
  flower paint only from `flor`, fruit/harvest paint only in the last
  stage, and no foliage ink below the soil line.
- `tests/test_silhouettes.py` — the look-alike species pairs stay
  distinguishable by silhouette (IoU) at every stage, not just `flor`.
- `tests/test_art_goldens.py` — per species×stage PNG snapshots in
  `tests/golden/art/`, compared with a small per-pixel channel tolerance
  and a 0.5% changed-pixel budget. Regenerate intentionally with:

  ```bash
  uv run pytest tests/test_art_goldens.py --update-goldens
  ```

  A failing golden writes a side-by-side diff PNG next to the golden so
  the difference is reviewable.

## Browser suite (opt-in, `-m browser`)

```bash
uv run pytest -m browser
```

Needs Chrome at `%ProgramFiles%\Google\Chrome\Application\chrome.exe`
and `websocket-client` (a dev dependency). Everything is opt-in, so CI
or a machine without Chrome simply skips. The harness
(`tests/browser_harness.py`) spins a `runserver` on `127.0.0.1:8024`
with `DEBUG=True` and a throwaway sqlite file, launches headless Chrome
with a temp `--user-data-dir`, and kills both by PID only.

- `tests/test_motion_browser.py` — motion regression: wind amplitude
  stays ordered by plant flexibility, the success growth sequence shows
  distinct stages, weather icons never go blank, the roots reveal grows
  top-to-bottom, and `prefers-reduced-motion` freezes every scene.
- `tests/test_e2e_journeys.py` — the core journeys over CDP: public
  pages render console-clean, login-by-code through onboarding, drag a
  plant and watch the issues card rise, undo restores, "Ver raíces"
  toggles, harvest log grows, share links work for a logged-out visitor
  and 404 after revoke, and a visited page renders offline from the
  service-worker cache. Every journey also asserts zero console errors.

`dev_qa_seed` (a DEBUG-only manage command) plants a deterministic QA
garden — about ten placements with known positions and a baseline of
four issues — and `dev_login_cookie` mints a session without the email
round-trip. The login journey itself reads the one-time code from the
dev server's console email output, so no test-only app hooks exist.

## One command: qa_all

```bash
uv run python scripts/qa_all.py
```

Starts the throwaway server, runs `measure_viewport` (layout overflow,
tap targets, axe-core) and `motion_review --amp` against it, tears it
down by PID, then runs the full `-m browser` pytest suite. Exits
non-zero if any step failed. Flags: `--skip-viewport`, `--skip-motion`,
`--skip-e2e`, `--shots DIR` (375 px light/dark screenshots), and
`-- <pytest args>` passes extra options to the e2e run.

## Markers and flags

- `-m browser` — opt into everything that needs Chrome.
- `--update-goldens` — regenerate `tests/golden/art/` (see above).

## Known bugs pinned by xfail(strict=True)

When a journey catches a real product bug, the test stays — marked
`xfail(strict=True)` with the bug reference — so the suite is green
while the bug is documented, and goes red the moment someone fixes it.

- **BUG-undo-count-null** (`test_j3_undo_restores`): undo PATCHes the
  whole placement snapshot; a plant without `count` sends `count: null`,
  which hits `int(None)` in `apps/spaces/api.py::_placement_fields` and
  returns 500. The toast still says "Cambio deshecho" while the plan
  silently keeps the wrong position.
- **BUG-underground-foliage** (`test_growth_progression`): ten species
  draw leaf fans below the soil line in `plant_svg` at
  crecimiento/flor/fruto — leaf rotations anchored at the soil line
  swing past horizontal (`saphi_art/archetypes.py`), and `plant_svg` has
  no soil clip (only the patio scene's `clipPath` masks it).
