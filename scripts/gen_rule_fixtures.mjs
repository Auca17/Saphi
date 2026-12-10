#!/usr/bin/env node
/**
 * Regenerate the saphi_rules test fixtures from the prototype's own JavaScript.
 *
 *   node scripts/gen_rule_fixtures.mjs
 *
 * How it works: the prototype is a single <script> IIFE that needs a browser.
 * We cut the script right after the rules section (the `clamp` helper), inject
 * a `return {...}` that exposes the internals, and close the IIFE there. All
 * DOM-dependent code below the cut is still parsed but never executed, so the
 * handful of globals that DO run earlier (document.documentElement,
 * localStorage, setInterval) get minimal stubs. Everything the fixtures assert
 * on — CATALOG, RELATIONS, SEED, computeIssues, freeSoil, findFreeSpot,
 * noonElevation, shadowLen — is the prototype's own code, not a transcription.
 *
 * Output: saphi_rules/tests/fixtures/catalog.json plus one JSON per seeded
 * space x season ("today", "winter", "summer"). Placement uids are normalized
 * to `<space>-<n>` so the expected issues are stable across regenerations.
 * `today` is recorded in each fixture; noon-elevation math for season="today"
 * depends on the real date, so regenerating on another day may shift Sombra
 * texts by a centimeter of shadow length — that is expected.
 */
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = readFileSync(path.join(root, "prototype", "saphi-prototype.html"), "utf8");
const body = html.match(/<script>([\s\S]*?)<\/script>/)[1];

const MARK = "const clamp = (v, a, b) => Math.min(b, Math.max(a, v));";
const idx = body.indexOf(MARK);
if (idx < 0) throw new Error("cut marker not found in prototype script");
const EXPORTS =
  "\n  return { CATALOG, RELATIONS, SOW_SOUTH, SEED, state, today, soilPH, hemi," +
  " latitude, seasonLabel, rAt, gapBetween, computeIssues, noonElevation," +
  " shadowLen, freeSoil, findFreeSpot };\n";
const iife = body.slice(0, idx + MARK.length) + EXPORTS + "})();";

// Minimal stubs for the few globals executed before the cut point.
globalThis.document = { documentElement: { dataset: {}, lang: "" } };
globalThis.localStorage = { getItem: () => null, setItem: () => {} };
globalThis.setInterval = () => 0;

const api = eval(iife);
const {
  CATALOG, RELATIONS, SOW_SOUTH, state, today, seasonLabel,
  computeIssues, freeSoil, findFreeSpot, noonElevation, shadowLen,
} = api;

const isoDate = (ms) => {
  const d = new Date(ms);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
};
const todayISO = isoDate(today.getTime());

const outDir = path.join(root, "saphi_rules", "tests", "fixtures");
mkdirSync(outDir, { recursive: true });

// Catalog fixture: species + pair relations, exactly as the prototype defines.
const plants = {};
for (const [pid, c] of Object.entries(CATALOG)) {
  plants[pid] = {
    name: c.name, g: c.g, sci: c.sci, kind: c.kind, family: c.family,
    h: c.h, sx: c.sx, sy: c.sy, sun: c.sun, water: c.water, ph: c.ph,
    life: c.life, rarity: c.rarity, color: c.color, emoji: c.e,
    traits: c.traits, days: c.days ?? null, count: c.count ?? null,
    sow_south: SOW_SOUTH[pid] ?? [],
    invasive: !!c.invasive, invasive_ar: !!c.invasiveAR,
    allelopathic: !!c.allelopathic, pollinator: !!c.pollinator, native: !!c.native,
  };
}
const meta = {
  generator: "scripts/gen_rule_fixtures.mjs",
  source: "prototype/saphi-prototype.html",
  generated_on: todayISO,
  note: "Ground truth produced by the prototype's own JS. Regenerate with: node scripts/gen_rule_fixtures.mjs",
};
writeFileSync(
  path.join(outDir, "catalog.json"),
  JSON.stringify({ meta, plants, relations: RELATIONS }, null, 2) + "\n",
);

// Per space x season: placements (with normalized uids) and the exact issue list.
for (const space of state.spaces) {
  space.plants.forEach((p, i) => { p.uid = `${space.id}-${i + 1}`; });
}
for (const space of state.spaces) {
  for (const season of ["today", "winter", "summer"]) {
    state.season = season;
    const issues = computeIssues(space).map((i) => ({
      a: i.a, b: i.b, severity: i.sev, type: i.type, confidence: i.conf,
      fix: i.fix ?? null, text: i.text,
    }));
    const fixture = {
      meta: { ...meta, season_label: seasonLabel(), season },
      space: {
        id: space.id, name: space.name, kind: space.kind,
        width_cm: space.w, length_cm: space.l, depth_cm: space.depth,
        cell_size_cm: space.cell, irrigation: space.irrigation,
        latitude: state.location.lat, hemisphere: "south",
        soil_ph: api.soilPH(), season, today: todayISO,
      },
      placements: space.plants.map((p) => ({
        id: p.uid, plant: p.pid, x_cm: p.x, y_cm: p.y,
        spread_x_cm: p.sx, spread_y_cm: p.sy, height_cm: p.h,
        pot_diameter_cm: p.pot ?? null, count: p.count ?? null,
        planted_at: p.planted != null ? isoDate(p.planted) : null,
      })),
      expected: {
        noon_elevation: noonElevation(),
        shadow_len_100cm: shadowLen(100),
        issues,
        free_soil: freeSoil(space),
        probe_free_spot_60x60: findFreeSpot(space, 60, 60),
      },
    };
    writeFileSync(
      path.join(outDir, `${space.id}_${season}.json`),
      JSON.stringify(fixture, null, 2) + "\n",
    );
    console.log(`${space.id}_${season}.json  issues=${issues.length}`);
  }
}
console.log(`catalog.json  plants=${Object.keys(plants).length} relations=${RELATIONS.length}`);
