/* Saphi sandbox (M3) — vanilla ES module, no build step.
   Ports the prototype's sandboxSVG + interactions onto the JSON API:
   the server re-runs saphi_rules on every change and returns issues/stats.
   Spanish UI copy mirrors the prototype strings. */

const rootEl = document.getElementById("stage");
if (!rootEl) throw new Error("sandbox: #stage not found");

/* ---------- state ---------- */
const state = JSON.parse(document.getElementById("saphi-state").textContent);
const space = state.space;
space.plants = state.plants; // placements live at the top level of the payload
const CATALOG = {};
for (const c of state.catalog) CATALOG[c.slug] = c;
/* Drawings of species not yet on the plan arrive after load from a
   year-cached URL (S6); a plant placed before they land keeps the plain
   dot fallback and is redrawn once they do. */
if (state.markers_url) {
  const loadMarkers = () => fetch(state.markers_url)
    .then((r) => (r.ok ? r.json() : null))
    .then((all) => {
      if (!all) return;
      const stale = space.plants.some((p) => CATALOG[p.pid] && !CATALOG[p.pid].icon);
      for (const slug in all) if (CATALOG[slug] && !CATALOG[slug].icon) Object.assign(CATALOG[slug], all[slug]);
      if (stale) drawSpace({ keepSheet: true });
    })
    .catch(() => {}); // offline: dots until the next visit
  if (document.readyState === "complete") setTimeout(loadMarkers, 0);
  else window.addEventListener("load", loadMarkers, { once: true });
}
let issues = state.issues;
let stats = state.stats;
let selected = null;
let settleUid = null;
let settleAt = 0; // performance.now() of the drop; the settle re-emits
// with negative delays so the PATCH redraw continues it instead of cutting it
const SETTLE_MS = 260; // one short settle on the drop spot, nothing else
let seenBadges = new Set(); // flag badges already popped, keyed uid:severity
const BADGE_R = 8.5; // attention-badge radius incl. stroke, in screen px
let resolvedUids = new Set(); // uids whose flag cleared on the last mutation
let rootsData = null; // cached /raices/ payload
let rootsUid = null; // phones: the one plant the cross-section is about
let rootsSel = null; // the selection the cross-section last followed
let viewMode = "top"; // "top" | "roots"
let shades = state.shades || []; // hand-drawn shade objects (S7)
let sunHours = state.sun_hours || {}; // placement uid -> sun under those shades
let zones = state.zones || []; // pool, patio, cut-out corners... (drawing order)
let selectedZone = null;
let sunMapOn = false; // "Mapa de sol": hours of direct sun over the whole bed
let selectedShade = null;
let sunClock = null; // sun-path mode (S7b): the scrubbed clock hour, null when off

const PREFS_KEY = `saphi-sandbox-${space.id}`;
const prefs = Object.assign(
  { showShadows: false },
  JSON.parse(localStorage.getItem(PREFS_KEY) || "{}"),
);
const savePrefs = () => { try { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); } catch (e) { /* private mode */ } };

const history = [];

/* ---------- helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const snap = (v, st) => Math.round(v / st) * st;
const dec = (n) => String(n).replace(".", ",");
const fmt1 = (n) => (Math.round(n * 10) / 10).toString().replace(".", ",");
const fmtM = (cm) => dec(Math.round(cm / 10) / 10);
const icon = (n, cls = "") => `<svg class="ic ${cls}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const plantByUid = (uid) => space.plants.find((p) => p.uid === uid);
const cat = (p) => CATALOG[p.pid];
const ART = { f: "la", m: "el" };
const the = (pid) => `${ART[CATALOG[pid].g] || "la"} ${CATALOG[pid].name}`;
const The = (pid) => the(pid).replace(/^./, (c) => c.toUpperCase());

/* ---------- pure layout helpers (no DOM; apps/spaces/tests/test_plan_math.py runs them) ---------- */
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
/* Ruler step: the smallest round metre step whose labels sit at least
   minGapPx apart at this scale — a 50 m side on a phone reads 0, 5, 10…
   instead of fifty colliding numbers. */
const RULER_STEPS_CM = [100, 200, 500, 1000, 2000, 5000, 10000];
function rulerStep(pxPerCm, minGapPx) {
  for (const st of RULER_STEPS_CM) if (st * pxPerCm >= minGapPx) return st;
  return RULER_STEPS_CM[RULER_STEPS_CM.length - 1];
}
/* The space a plant takes is a square on the plan (a bed is worked in
   squares, and a square lines up with its neighbours and the grid). Always
   centred on the plant's own origin, so scaling it never drifts. */
function plotAttrs(sx, sy, x = 0, y = 0) {
  return `x="${+(x - sx / 2).toFixed(2)}" y="${+(y - sy / 2).toFixed(2)}" width="${+sx.toFixed(2)}" height="${+sy.toFixed(2)}" rx="${+(Math.min(sx, sy) * 0.14).toFixed(2)}"`;
}
/* Share of its adult size a plant has today (1 = grown, or no way to know). */
const sizeNow = (p) => (p.grow != null ? Math.max(p.grow, 0.2) : 1);
/* Tall enough today to shade the ground like a small tree. */
const isTall = (p) => p.h * sizeNow(p) >= 150;
/* The pot, seen from above: a marked rim in the plant's own proportions, so
   a long plant sits in a long pot and never crosses a circle. It is as big
   as the pot, or as the plant when that already hides it. */
const potRound = (p) => (p.pot_shape ? p.pot_shape === "round" : Math.abs(p.sx - p.sy) <= Math.max(p.sx, p.sy) * 0.15);
function potSVG(p, sx, sy, px) {
  const f = Math.max(1, p.pot / Math.max(sx, sy)), w = sx * f, l = sy * f;
  const rim = clamp(Math.min(w, l) * 0.08, 2.5 * px, 5 * px);
  const paint = `class="pot" fill="var(--pot-soil)" stroke="var(--pot)" stroke-width="${rim}"`;
  return potRound(p)
    ? `<ellipse rx="${(w - rim) / 2}" ry="${(l - rim) / 2}" ${paint}/>`
    : `<rect ${plotAttrs(w - rim, l - rim)} ${paint}/>`;
}
/* A plant is drawn at its real footprint, but never under minPx screen
   radius: a 30 cm lettuce in a 20 x 50 m patio must still be seen and
   tapped. Returns the radius in cm. When it grows a footprint the plant is
   drawn as a pin (dot + true-size outline) over an invisible tap target,
   so small plants never look like they overlap when they don't (S2). */
/* A low plant growing under a tree: same test as saphi_rules
   (under_canopy). It neither crowds the tree nor caps its size. */
function underCanopy(a, b) {
  const [tree, low] = a.h >= b.h ? [a, b] : [b, a];
  if (tree.h < 250 || tree.h < 2 * low.h) return false;
  return Math.hypot(low.x - tree.x, low.y - tree.y) - Math.max(low.sx, low.sy) / 2 >= 30;
}
/* The free stretch a plant can fill along one axis: up to the edge of the
   space, or up to the first neighbour level with it. Each end says what
   stops it. A neighbour already on top of the plant caps nothing. */
function sizeRoom(p, axis) {
  const across = axis === "x" ? "y" : "x", s = "s" + axis, t = "s" + across;
  const room = { lo: 0, hi: axis === "x" ? space.w : space.l, loBy: null, hiBy: null };
  for (const q of space.plants) {
    if (q.uid === p.uid || underCanopy(p, q)) continue;
    if (Math.abs(q[across] - p[across]) >= (p[t] + q[t]) / 2 - 0.5) continue;
    const near = q[axis] - q[s] / 2, far = q[axis] + q[s] / 2;
    if (far <= p[axis] && far > room.lo) { room.lo = far; room.loBy = q; }
    else if (near >= p[axis] && near < room.hi) { room.hi = near; room.hiBy = q; }
  }
  return room;
}
/* Largest size the slider offers; never under the size it already has. */
const sizeCap = (p, axis) => {
  const r = sizeRoom(p, axis);
  return Math.max(p["s" + axis], Math.floor(r.hi - r.lo));
};
function markerRadius(spreadCm, pxPerCm, minPx = 9) {
  return Math.max(spreadCm / 2, minPx / pxPerCm);
}
/* Depth-axis tick step (cm) for the roots chart: round, >= minGapPx apart. */
const DEPTH_STEPS_CM = [10, 20, 50, 100, 200];
function depthStep(pxPerCm, minGapPx) {
  for (const st of DEPTH_STEPS_CM) if (st * pxPerCm >= minGapPx) return st;
  return DEPTH_STEPS_CM[DEPTH_STEPS_CM.length - 1];
}
/* Roots as roots (S4): tapered strokes drawn per root type from the crown
   (x, gy) down to exactly depthPx, within ±halfSpreadPx. A tiny seeded
   generator keeps each plant's shape stable between redraws. */
function seeded(seed) {
  let s = (Math.abs(Math.round(seed)) % 2147483646) + 1;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
}
// one quadratic root p0 -> p1 bent through c, as n segments thinning w0 -> w1
function taper(p0, c, p1, w0, w1, n = 6) {
  let out = "", px = p0[0], py = p0[1];
  for (let i = 1; i <= n; i++) {
    const t = i / n, u = 1 - t;
    const x = u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0];
    const y = u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1];
    const w = w0 + (w1 - w0) * (i - 0.5) / n;
    out += `<path d="M${px.toFixed(1)} ${py.toFixed(1)}L${x.toFixed(1)} ${y.toFixed(1)}" stroke-width="${w.toFixed(2)}"/>`;
    px = x; py = y;
  }
  return out;
}
function rootStrokes(kind, x, gy, depthPx, halfSpreadPx, color, seed) {
  const r = seeded(seed * 7919 + 13);
  const D = depthPx, S = Math.max(halfSpreadPx, 3);
  const j = (k) => (r() - 0.5) * k;
  const crown = clamp(S * 0.12, 1.6, 4.5); // the thickest a root gets at the crown
  let s = "";
  // a fan of fine roots from (cx, cy) down to the full depth
  const fibres = (cx, cy, n, w0, reach = 1) => {
    for (let i = 0; i < n; i++) {
      const f = n === 1 ? 0 : (i / (n - 1)) * 2 - 1;              // -1 .. 1 across the spread
      const ex = cx + f * S * (0.55 + r() * 0.4) * reach;
      const ey = gy + D * (i % 3 === 0 ? 1 : 0.7 + r() * 0.28);   // every third root goes all the way
      const c = [cx + f * S * 0.45 + j(S * 0.2), cy + (ey - cy) * (0.3 + r() * 0.2)];
      s += taper([cx + j(2), cy], c, [ex, ey], w0, 0.35, 5);
    }
  };
  if (kind === "pivotante") {
    const tip = [x + j(S * 0.25), gy + D];
    s += taper([x, gy], [x + j(S * 0.3), gy + D * 0.5], tip, crown * 1.5, 0.6, 8);
    for (let i = 0; i < 6; i++) { // side roots leave the taproot and arc outwards
      const t = 0.12 + i * 0.11, side = i % 2 ? 1 : -1;
      const sx = x + (tip[0] - x) * t, sy = gy + D * t;
      const ex = sx + side * S * (0.45 + r() * 0.5), ey = Math.min(sy + D * (0.08 + r() * 0.12), gy + D * 0.8);
      s += taper([sx, sy], [sx + side * S * 0.3, sy + 2], [ex, ey], crown * 0.55, 0.3, 4);
    }
  } else if (kind === "rizoma") {
    const ry = gy + Math.min(D * 0.12, 10);
    for (const side of [-1, 1]) { // thin runners just under the soil, with nodes
      const end = [x + side * S, ry + j(4)];
      s += taper([x, gy + 2], [x + side * S * 0.5, ry + j(6)], end, 2.2, 1.1, 8);
      const nodes = Math.max(2, Math.round(S / 16));
      for (let k = 1; k <= nodes; k++) { // fine roots hanging from each node
        const nx = x + side * S * (k / nodes) * 0.95;
        const ny = ry + j(2);
        const deep = k === 1 ? gy + D : ny + (gy + D - ny) * (0.45 + r() * 0.45);
        s += taper([nx, ny], [nx + j(6), (ny + deep) / 2], [nx + j(8), deep], 1, 0.3, 4);
      }
    }
  } else if (kind === "bulbo" || kind === "tuberosa") {
    const by = gy + Math.min(D * 0.22, 16), rx = clamp(S * 0.35, 4, 9);
    if (kind === "bulbo") {
      s += `<ellipse cx="${x.toFixed(1)}" cy="${by.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${(rx * 1.2).toFixed(1)}" fill="${color}" fill-opacity=".45" stroke-width="1.2"/>`;
      fibres(x, by + rx * 1.1, 7, 1.2, 0.6);
    } else {
      for (const side of [-1, 1]) { // tubers on short stolons
        const tx = x + side * S * 0.45, ty = by + rx * 0.8;
        s += taper([x, gy + 2], [x + side * S * 0.2, by], [tx, ty - rx * 0.6], 1.2, 0.8, 4);
        s += `<ellipse cx="${tx.toFixed(1)}" cy="${ty.toFixed(1)}" rx="${(rx * 1.3).toFixed(1)}" ry="${rx.toFixed(1)}" fill="${color}" fill-opacity=".45" stroke-width="1.2"/>`;
      }
      fibres(x, gy + 4, 7, 1.3);
    }
  } else {
    fibres(x, gy, 11, crown * 0.6 + 0.5); // fasciculada (and unknown)
  }
  return `<g class="rt-roots" stroke="${color}" stroke-linecap="round" fill="none">${s}</g>`;
}
/* Root-tip tag placement: beside the tip if free, else the nearest free
   slot down/up (alternating sides) so no tag covers another; returns the
   box plus dy so the caller draws a leader when it moved. */
function placeTag(tx, ty, w, h, placed, b) {
  const hit = (x, y) => placed.some((o) => x < o.x + o.w + 3 && x + w + 3 > o.x && y < o.y + o.h + 2 && y + h + 2 > o.y);
  const fits = (x, y) => x >= b.x0 && x + w <= b.x1 && y >= b.y0 && y + h <= b.y1;
  const slots = [0];
  for (let k = 1; k <= 14; k++) slots.push(k * (h + 2), -k * (h + 2));
  const rightFirst = tx + 8 + w <= b.x1;
  for (const dy of slots) {
    for (const right of rightFirst ? [true, false] : [false, true]) {
      const x = right ? tx + 8 : tx - 8 - w, y = ty - h / 2 + dy;
      if (fits(x, y) && !hit(x, y)) {
        const box = { x, y, w, h, dy, right };
        placed.push(box);
        return box;
      }
    }
  }
  const box = { x: clamp(tx + 8, b.x0, b.x1 - w), y: clamp(ty - h / 2, b.y0, b.y1 - h), w, h, dy: 0, right: true };
  placed.push(box);
  return box;
}
/* "Raíces en este corte": one row per species, with a count. */
function groupRoots(items) {
  const rows = new Map();
  for (const it of items) {
    const g = rows.get(it.pid) || { ...it, count: 0, uids: [], pots: 0 };
    g.count += 1; g.uids.push(it.uid); if (it.pot) g.pots += 1;
    rows.set(it.pid, g);
  }
  return [...rows.values()];
}
/* Plan labels (S5): two boxes {x0, y0, x1, y1} overlap (with `pad` room
   around them)? and the first candidate box that overlaps none of `taken`
   (-1 when every candidate is blocked). */
function boxesHit(a, b, pad = 0) {
  return a.x0 < b.x1 + pad && a.x1 > b.x0 - pad && a.y0 < b.y1 + pad && a.y1 > b.y0 - pad;
}
/* A row of small plants ("Zanahoria ×14") repeats its drawing: how wide each
   one gets and where they stand, inside a sx × sy box centred on 0,0. When
   they would fall under `least`, only as many as stay readable are drawn
   (the label keeps the real number). Mirrored in apps/spaces/rows.py. */
function plantRow(sx, sy, n, least) {
  const m = Math.max(1, Math.min(n || 1, Math.max(1, Math.floor(sx / least)) * Math.max(1, Math.floor(sy / least))));
  let best = null;
  for (let rows = 1; rows <= m; rows++) {
    const cell = Math.min(sx / Math.ceil(m / rows), sy / rows);
    if (!best || cell > best.cell) best = { rows, cell };
  }
  const cols = Math.ceil(m / best.rows), spots = [];
  for (let i = 0; i < m; i++) {
    const r = Math.floor(i / cols), here = Math.min(cols, m - r * cols); // a short last row stays centred
    spots.push([((i % cols) + 0.5) * (sx / here) - sx / 2, (r + 0.5) * (sy / best.rows) - sy / 2]);
  }
  return { cell: best.cell, spots };
}
function firstFree(cands, taken, pad = 0) {
  for (let i = 0; i < cands.length; i++) if (!taken.some((t) => boxesHit(cands[i], t, pad))) return i;
  return -1;
}
/* Hand-drawn shade (S7): a dragged shade snaps to the grid and keeps its
   rectangle inside the bed grown by `margin` (solid things may stand up
   to 5 m off the bed: a medianera, the neighbour's tree); a resized one
   never drops under one cell (10 cm minimum, the server's floor).
   mode: "move" | "size". */
function shadeRect(s, dx, dy, mode, W, L, cell, margin = 0) {
  const sn = (v) => Math.round(v / cell) * cell;
  const m = margin;
  if (mode === "size") {
    const min = Math.max(cell, 10);
    return { x: s.x, y: s.y, w: clamp(sn(s.w + dx), min, W + m - s.x), l: clamp(sn(s.l + dy), min, L + m - s.y) };
  }
  return { x: clamp(sn(s.x + dx), -m, W + m - s.w), y: clamp(sn(s.y + dy), -m, L + m - s.l), w: s.w, l: s.l };
}
/* Shade that moves with the sun (S7b). The same math as saphi_rules/sun.py
   (solar_position, shadow_vector, in_shadow) — a parity test runs these
   under node against the Python. The server stays the judge of warnings;
   the client only animates. */
function solarPosition(lat, doy, solarHour) {
  const r = Math.PI / 180;
  const phi = lat * r;
  const decl = 23.44 * Math.sin((2 * Math.PI * (284 + doy)) / 365) * r;
  const w = 15 * (solarHour - 12) * r;
  const sinE = Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(w);
  const elev = Math.asin(clamp(sinE, -1, 1)) / r;
  // formula azimuth counts from south; +180 puts it clockwise from north
  const az = (Math.atan2(Math.sin(w), Math.cos(w) * Math.sin(phi) - Math.tan(decl) * Math.cos(phi)) / r + 180) % 360;
  return { elev, az };
}
/* Plan offset (cm) from an object's top to its shadow: away from the sun;
   the plan's top edge faces `ori` degrees clockwise from north. */
function shadowVector(heightCm, elev, az, ori) {
  const r = Math.PI / 180;
  const len = heightCm / Math.tan(elev * r);
  const a = (az - ori) * r;
  return [-Math.sin(a) * len, Math.cos(a) * len];
}
// how high up each solid thing blocks the sun (share of its height)
const SHADOW_FROM = { wall: 0, tree: 0.2, roof: 1 };
/* Is (x, y) in the shadow a solid object o {kind, x, y, w, l} casts along
   (dx, dy)? The footprint swept from SHADOW_FROM x d to d; a tree is the
   ellipse inscribed in its footprint. */
function inShadow(o, x, y, dx, dy) {
  let lo = o.base ?? SHADOW_FROM[o.kind] ?? 0, hi = 1;
  if (o.kind === "tree") {
    const a = o.w / 2, b = o.l / 2;
    if (a <= 0 || b <= 0) return false;
    const u0 = (x - o.x - a) / a, v0 = (y - o.y - b) / b, ux = dx / a, vy = dy / b;
    const qa = ux * ux + vy * vy, qb = u0 * ux + v0 * vy, qc = u0 * u0 + v0 * v0 - 1;
    if (qa < 1e-12) return qc <= 0;
    const disc = qb * qb - qa * qc;
    if (disc < 0) return false;
    const rt = Math.sqrt(disc);
    return Math.max((qb - rt) / qa, lo) <= Math.min((qb + rt) / qa, hi);
  }
  for (const [p, d, start, size] of [[x, dx, o.x, o.w], [y, dy, o.y, o.l]]) {
    if (Math.abs(d) < 1e-9) { if (p < start || p > start + size) return false; continue; }
    let t1 = (p - start - size) / d, t2 = (p - start) / d;
    if (t1 > t2) [t1, t2] = [t2, t1];
    lo = Math.max(lo, t1); hi = Math.min(hi, t2);
    if (lo > hi) return false;
  }
  return true;
}
/* Convex hull (monotone chain) of [x, y] points: the swept shadow outline. */
function hull(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [], upper = [];
  for (const q of p) { while (lower.length >= 2 && cross(lower.at(-2), lower.at(-1), q) <= 0) lower.pop(); lower.push(q); }
  for (const q of p.reverse()) { while (upper.length >= 2 && cross(upper.at(-2), upper.at(-1), q) <= 0) upper.pop(); upper.push(q); }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}
/* The plot's edge without the corners cut off it, as closed corner lists.
   The same math as saphi_rules/geometry.py (terrain_outline); a parity test
   runs both. cuts: [{x, y, w, l}]. */
function terrainOutline(W, L, cuts) {
  const boxes = cuts.map((c) => [Math.max(0, c.x), Math.max(0, c.y), Math.min(W, c.x + c.w), Math.min(L, c.y + c.l)])
    .filter((b) => b[0] < b[2] && b[1] < b[3]);
  const marks = (end, a, b) => [...new Set([0, end, ...boxes.map((x) => x[a]), ...boxes.map((x) => x[b])])].sort((p, q) => p - q);
  const xs = marks(W, 0, 2), ys = marks(L, 1, 3);
  const inside = (i, j) => i >= 0 && j >= 0 && i < xs.length - 1 && j < ys.length - 1
    && !boxes.some((b) => b[0] <= xs[i] && xs[i] < b[2] && b[1] <= ys[j] && ys[j] < b[3]);
  const next = new Map();
  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < ys.length - 1; j++) {
    if (!inside(i, j)) continue;
    for (const [ni, nj, a, b] of [[i, j - 1, [i, j], [i + 1, j]], [i + 1, j, [i + 1, j], [i + 1, j + 1]],
      [i, j + 1, [i + 1, j + 1], [i, j + 1]], [i - 1, j, [i, j + 1], [i, j]]]) {
      if (inside(ni, nj)) continue;
      const k = a.join();
      if (!next.has(k)) next.set(k, []);
      next.get(k).push(b);
    }
  }
  const loops = [];
  while (next.size) {
    const start = [...next.keys()].map((k) => k.split(",").map(Number)).sort((a, b) => a[0] - b[0] || a[1] - b[1])[0];
    const loop = [];
    let at = start;
    do {
      loop.push(at);
      const k = at.join(), ends = next.get(k), to = ends.pop();
      if (!ends.length) next.delete(k);
      at = to;
    } while (at.join() !== start.join());
    const n = loop.length;
    loops.push(loop.filter((p, k) => {
      const a = loop[(k + n - 1) % n], b = loop[(k + 1) % n];
      return !((a[0] === p[0] && p[0] === b[0]) || (a[1] === p[1] && p[1] === b[1]));
    }).map(([i, j]) => [xs[i], ys[j]]));
  }
  return loops;
}
/* What covers a point of the plan, like saphi_rules (zone_at): outside the
   plot wins, else the zone drawn last. */
function zoneAt(list, x, y) {
  let found = null;
  for (const z of list) {
    if (!(z.x < x && x < z.x + z.w && z.y < y && y < z.y + z.l)) continue;
    if (z.round && (((x - z.x) / z.w) * 2 - 1) ** 2 + (((y - z.y) / z.l) * 2 - 1) ** 2 > 1) continue;
    if (z.kind === "out") return z;
    found = z;
  }
  return found;
}
/* "18.5" -> "18:30": clock hours as a beginner reads them. */
function clockLabel(h) {
  const m = Math.round(h * 60), hh = Math.floor(m / 60) % 24, mm = m % 60;
  return `${hh}:${String(mm).padStart(2, "0")}`;
}
/* [7, 8, 9, 15] -> "de 7 a 10 h y de 15 a 16 h", like saphi_rules/sun.hour_ranges */
function hourRanges(hours) {
  const spans = [];
  for (const h of [...hours].sort((a, b) => a - b)) {
    if (spans.length && spans.at(-1)[1] === h) spans.at(-1)[1] = h + 1; else spans.push([h, h + 1]);
  }
  const parts = spans.map(([a, b]) => `de ${a} a ${b} h`);
  return listWords(parts);
}
/* ["a", "b", "c"] -> "a, b y c" */
function listWords(parts) {
  return parts.length <= 2 ? parts.join(" y ") : `${parts.slice(0, -1).join(", ")} y ${parts.at(-1)}`;
}
/* ---------- end pure layout helpers ---------- */

/* ---------- sun ---------- */
const D2R = Math.PI / 180;
const sunHour = 12; // the plan rests on the noon shadow
function sunPos(hour) {
  // coarse solar position at a SOLAR hour (12 = the sun at its highest)
  return solarPosition(state.sun.latitude ?? -34.6, state.sun.day_of_year ?? 172, hour);
}
// the plan speaks local clock time: in Mendoza the sun peaks near 13:35
const SOLAR_NOON = state.sun.solar_noon_h ?? 13.59;
const SUNRISE = state.sun.sunrise_h ?? 6.5, SUNSET = state.sun.sunset_h ?? 20.5;
const sunAtClock = (clock) => sunPos(clock - (SOLAR_NOON - 12));

/* One plant's cast shadow: footprint stretched along the shadow vector.
   World azimuth az maps to plan angle az + 90 - orientation (screen angle,
   clockwise from east, y down). */
function shadeFor(p, hour) {
  if (isTall(p)) return ""; // drawn with the walls and trees (sunCasters)
  const { elev, az } = sunPos(hour);
  if (elev <= 2) return "";
  const len = Math.min((p.h * sizeNow(p)) / Math.tan(elev * D2R), 400), k = sizeNow(p);
  const a = (az + 90 - (space.orientation_deg || 0)) * D2R;
  const cx = Math.cos(a), sy = Math.sin(a);
  const rx = Math.hypot((p.sx / 2) * cx, (p.sy / 2) * sy) * k + len / 2;
  const ry = Math.hypot((p.sx / 2) * sy, (p.sy / 2) * cx) * k;
  const mx = p.x + (cx * len) / 2, my = p.y + (sy * len) / 2;
  const op = (clamp(elev / 18, 0.15, 1) * 0.09).toFixed(2);
  return `<ellipse class="shade" data-uid="${p.uid}" cx="${mx.toFixed(1)}" cy="${my.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" transform="rotate(${(a / D2R).toFixed(1)} ${mx.toFixed(1)} ${my.toFixed(1)})" fill="var(--ink)" fill-opacity="${op}"/>`;
}

/* One plain sentence for the "Ver sombras" row in Detalles — the engine
   already knows who shades whom; a beginner needs words, not degrees. */
function sunSentence() {
  if (shades.length) {
    const low = new Set(issues.filter((i) => i.kind === "low_sun").map((i) => i.a)).size;
    const n = shades.length;
    return `Dibujaste ${n} ${n === 1 ? "sombra" : "sombras"}. ${low ? `${low === 1 ? "Una planta recibe" : `${low} plantas reciben`} menos sol del que necesita${low === 1 ? "" : "n"}.` : "Las plantas que quedan debajo reciben el sol que necesitan."}`;
  }
  const shade = issues.find((i) => i.kind === "shade");
  const when = state.sun.season_label === "hoy" ? "de hoy" : state.sun.season_label;
  if (shade) {
    const a = plantByUid(shade.a), b = plantByUid(shade.b);
    if (a && b) return `Al mediodía ${when}, ${the(a.pid)} le da sombra a ${the(b.pid)}.`;
  }
  const side = state.sun.hemisphere === "south" ? "sur" : "norte";
  return `Al mediodía ${when}, el sol pega del ${side === "sur" ? "norte" : "sur"}: las plantas altas dan sombra hacia el ${side}.`;
}
let seenPairs = new Set(); // "a:b:sev" keys — pair lines draw once per session

/* ---------- hand-drawn shade (S7, S7b) ---------- */
/* Things that shade the plan. Solid ones (a wall, a roof or eave, the
   neighbour's tree) are drawn as themselves with a height, and their
   shadow follows the sun hour by hour: long in the morning, short at
   midday, long again at dusk. A shade cloth is the patch under it, with
   its hours and the % of sun it blocks. The server turns all of it into
   effective sun hours per plant ("Poco sol"). */
const SHADE_KINDS = {
  wall: { name: "Pared", the: "la pared", hint: "Una pared o medianera. Su sombra se mueve con el sol.", solid: true,
    heights: [["Pared baja", 100], ["Medianera", 250], ["Casa de 1 piso", 300], ["Casa de 2 pisos", 600]] },
  roof: { name: "Techo o alero", the: "el techo", hint: "Un techo, alero o galería sobre parte del espacio.", solid: true,
    heights: [["Alero o galería", 250], ["Techo de 1 piso", 300], ["Techo de 2 pisos", 600]] },
  tree: { name: "Árbol del vecino", the: "el árbol del vecino", hint: "Su copa da sombra, aunque esté del otro lado.", solid: true,
    heights: [["Arbusto grande", 300], ["Árbol", 600], ["Árbol grande", 1000], ["Árbol muy grande", 1500]] },
  cloth: { name: "Media sombra", the: "la media sombra", hint: "Una malla o lona que frena una parte del sol y deja pasar el resto.", hours: [0, 24] },
};
const SHADE_MARGIN = 500; // solid things may stand this far off the bed (cm)
const isSolid = (sh) => !!SHADE_KINDS[sh.kind]?.solid;
// "Todo el día" is stored as 0-24 so it covers any season's daylight
const HOUR_PRESETS = [["Mañana", 7, 12], ["Siesta", 12, 16], ["Tarde", 16, 20], ["Todo el día", 0, 24]];
const CLOTH_PCTS = [35, 50, 65, 80]; // sold by the % of sun they block
const shadeById = (id) => shades.find((s) => s.id === id);
const allDay = (s) => s.from <= 0 && s.to >= 24;
// "from sunrise" / "until dark" read as words, never "0 h" or "24 h"
const shadeHours = (s) => (allDay(s) ? "todo el día"
  : s.from <= 0 ? `hasta las ${s.to} h` : s.to >= 24 ? `desde las ${s.from} h` : `de ${s.from} a ${s.to} h`);
const shortHours = (s) => (allDay(s) ? "todo el día"
  : s.from <= 0 ? `hasta las ${s.to} h` : s.to >= 24 ? `desde las ${s.from} h` : `${s.from}–${s.to} h`);
const fmtHeight = (cm) => `${dec(Math.round(cm / 10) / 10)} m`;
const heightName = (sh) => SHADE_KINDS[sh.kind].heights?.find(([, v]) => v === sh.h)?.[0];
const shadeTag = (s) => (isSolid(s)
  ? `${heightName(s) || SHADE_KINDS[s.kind].name} · ${fmtHeight(s.h || 0)}`
  : `${SHADE_KINDS[s.kind].name} ${s.pct} % · ${shortHours(s)}`);
const fmtH = (v) => dec(Math.round(v * 2) / 2); // hours to the nearest half

/* Where the sun is at a clock hour, and each solid thing's shadow then. */
function solidShadows(clock) {
  const { elev, az } = sunAtClock(clock);
  if (elev <= 0.5) return { elev, az, list: [] };
  const ori = space.orientation_deg || 0;
  return { elev, az, list: sunCasters().filter((sh) => isSolid(sh) && sh.h > 0).map((sh) => ({ sh, d: shadowVector(sh.h, elev, az, ori) })) };
}
/* One solid thing's shadow on the ground, drawn the way inShadow decides
   it: the footprint swept along d (walls and roofs: the hull of the two
   ends; trees: the canopy ellipse repeated along the sweep). */
function shadowShapeSVG(sh, d) {
  const t0 = sh.base ?? SHADOW_FROM[sh.kind] ?? 0;
  // a sunset shadow runs for kilometres: draw it long enough to leave the plan
  const k = Math.min(1, 40000 / Math.max(1, Math.hypot(d[0], d[1])));
  const dx = d[0] * k, dy = d[1] * k;
  if (sh.kind === "tree") {
    const n = clamp(Math.ceil((Math.hypot(dx, dy) * (1 - t0)) / (Math.min(sh.w, sh.l) / 3)), 1, 40);
    let s = "";
    for (let i = 0; i <= n; i++) {
      const t = t0 + ((1 - t0) * i) / n;
      s += `<ellipse cx="${(sh.x + sh.w / 2 + dx * t).toFixed(1)}" cy="${(sh.y + sh.l / 2 + dy * t).toFixed(1)}" rx="${sh.w / 2}" ry="${sh.l / 2}"/>`;
    }
    return s;
  }
  const corners = [[sh.x, sh.y], [sh.x + sh.w, sh.y], [sh.x + sh.w, sh.y + sh.l], [sh.x, sh.y + sh.l]];
  const pts = [];
  for (const t of [t0, 1]) for (const [cx, cy] of corners) pts.push([cx + dx * t, cy + dy * t]);
  return `<polygon points="${hull(pts).map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}"/>`;
}
function solidShadowsSVG(clock) {
  return solidShadows(clock).list.map(({ sh, d }) => `<g class="obs-shadow">${shadowShapeSVG(sh, d)}</g>`).join("");
}

function shadeDefs(px) {
  // cloth: a fine mesh; roof: slate courses; shadows clip to the bed
  const m = 7 * px;
  return `<pattern id="shd-mesh" width="${m}" height="${m}" patternUnits="userSpaceOnUse"><rect width="${m}" height="${m}" class="shd-wash" opacity=".45"/><path d="M0 0H${m}M0 0V${m}" class="shd-line" stroke-width="${0.9 * px}"/></pattern>`
    + `<pattern id="shd-roof" width="${9 * px}" height="${9 * px}" patternUnits="userSpaceOnUse"><rect width="${9 * px}" height="${9 * px}" class="roof-fill"/><path d="M0 ${8.5 * px}H${9 * px}" class="roof-line" stroke-width="${0.9 * px}"/></pattern>`;
}

function shadeObjectsSVG(px, scale) {
  let s = `<g class="shd-layer">`;
  for (const sh of shades) {
    const on = selectedShade === sh.id;
    const k = SHADE_KINDS[sh.kind];
    const label = isSolid(sh)
      ? `${esc(k.name)} de ${fmtHeight(sh.h || 0)}, su sombra se mueve con el sol`
      : `${esc(k.name)} de ${sh.pct} %, tapa el sol ${shadeHours(sh)}`;
    s += `<g class="shd shd-${sh.kind}${on ? " on" : ""}" data-sid="${sh.id}" tabindex="0" role="button" aria-label="${label}. Enter para editarla, flechas para moverla">`;
    const dash = on ? "" : ` stroke-dasharray="${5 * px} ${3 * px}"`;
    if (sh.kind === "tree") {
      // canopy seen from above, with its trunk
      s += `<ellipse class="shd-body" cx="${sh.x + sh.w / 2}" cy="${sh.y + sh.l / 2}" rx="${sh.w / 2}" ry="${sh.l / 2}" stroke-width="${(on ? 2 : 1.2) * px}"${dash}/>`;
      s += `<circle class="tree-trunk" cx="${sh.x + sh.w / 2}" cy="${sh.y + sh.l / 2}" r="${Math.max(3 * px, Math.min(sh.w, sh.l) * 0.06)}"/>`;
    } else {
      const fill = sh.kind === "cloth" ? "url(#shd-mesh)" : sh.kind === "roof" ? "url(#shd-roof)" : "";
      s += `<rect class="shd-body" x="${sh.x}" y="${sh.y}" width="${sh.w}" height="${sh.l}" rx="${sh.kind === "wall" ? px : 4 * px}"${fill ? ` fill="${fill}"` : ""} stroke-width="${(on ? 2 : 1.2) * px}"${sh.kind === "wall" ? "" : dash}/>`;
    }
    // the tag names it in words; a thin wall carries it just beside itself
    const full = shadeTag(sh), short = k.name;
    const room = sh.w * scale - 12;
    const tag = full.length * 5.6 <= room ? full : short.length * 5.6 <= room ? short : "";
    if (tag) {
      const inside = sh.l * scale >= 22;
      const ty = inside ? sh.y + 14 * px : sh.y + sh.l + 12 * px;
      s += `<text class="shd-tag" x="${sh.x + 6 * px}" y="${ty}" font-size="${10 * px}" stroke-width="${3 * px}">${esc(tag)}</text>`;
    }
    s += `</g>`;
  }
  return s + `</g>`;
}
/* Resize grip of the selected shade, drawn above the plants so a plant
   on the corner never hides it; finger-sized hit area around the dot. */
function shadeGripSVG(px) {
  const sh = selectedShade != null ? shadeById(selectedShade) : null;
  if (!sh) return "";
  return `<g class="shd-grip" data-sid="${sh.id}" transform="translate(${sh.x + sh.w} ${sh.y + sh.l})"><circle r="${22 * px}" fill="transparent"/><circle r="${7 * px}" class="shd-grip-dot" stroke-width="${1.6 * px}"/></g>`;
}

/* ---------- the ground: the plot's shape and what covers it ---------- */
/* A space is still width x length, but a real garden is not a rectangle:
   "fuera del terreno" cuts a corner off (an L), a pool, a patio, a path or
   the house take soil away, a planter puts it back. Same drawing as
   apps/spaces/ground.py, with a little texture on top. */
const ZONE_KINDS = {
  out: { name: "Recorte del terreno", the: "el recorte", hint: "Quitale una esquina o un pedazo: así queda en forma de L." },
  pool: { name: "Pileta", the: "la pileta", hint: "Rectangular u ovalada, donde está de verdad.", round: true },
  deck: { name: "Patio o losa", the: "el patio", hint: "Piso firme: ahí solo van plantas en maceta.", round: true },
  path: { name: "Camino", the: "el camino", hint: "Por donde caminás y no plantás." },
  build: { name: "Casa o quincho", the: "la casa", hint: "También un galpón o la cochera." },
  bed: { name: "Cantero", the: "el cantero", hint: "Un sector con tierra y borde, para armar grupos.", round: true },
};
const STAGE_WORDS = { brote: "Brote", crecimiento: "Creciendo", flor: "En flor", fruto: "Madura" };
const zoneById = (id) => zones.find((z) => z.id === id);
const zoneSize = (z) => `${fmtM(z.w)} × ${fmtM(z.l)} m`;
/* Can this plant live at (x, y)? A pot may stand on a patio or a path. */
function hasGround(p, x, y) {
  const z = zoneAt(zones, x, y);
  return !z || z.kind === "bed" || (!!p.pot && (z.kind === "deck" || z.kind === "path"));
}
const plotLoops = () => terrainOutline(space.w, space.l, zones.filter((z) => z.kind === "out"));
const plotPath = (loops) => loops.map((l) => `M${l.map((p) => p.join(" ")).join("L")}Z`).join("");

/* The same outline with its corners rounded, like the glass cards around it. */
function softPath(loops, r) {
  return loops.map((l) => l.map(([x, y], i) => {
    const near = ([ax, ay]) => {
      const d = Math.hypot(ax - x, ay - y) || 1, k = Math.min(r, d / 2) / d;
      return `${+(x + (ax - x) * k).toFixed(2)} ${+(y + (ay - y) * k).toFixed(2)}`;
    };
    return `${i ? "L" : "M"}${near(l.at(i - 1))}Q${x} ${y} ${near(l[(i + 1) % l.length])}`;
  }).join("") + "Z").join("");
}
function groundDefs(px) {
  return `<clipPath id="bed-clip"><path id="bed-clip-d" d="${softPath(plotLoops(), 8 * px)}" clip-rule="evenodd"/></clipPath>`;
}
function zoneBox(z, cls, inset, rx, attrs) {
  const w = Math.max(z.w - 2 * inset, 0.1), l = Math.max(z.l - 2 * inset, 0.1);
  return z.round
    ? `<ellipse class="${cls}" cx="${z.x + z.w / 2}" cy="${z.y + z.l / 2}" rx="${w / 2}" ry="${l / 2}" ${attrs}/>`
    : `<rect class="${cls}" x="${z.x + inset}" y="${z.y + inset}" width="${w}" height="${l}" rx="${Math.min(rx, w / 2, l / 2)}" ${attrs}/>`;
}
function zoneBody(z, u) {
  if (z.kind === "pool") {
    let d = "";
    const rows = clamp(Math.floor(z.l / (z.w * 0.35 + 1)) + 1, 1, 4);
    for (let i = 1; i <= rows; i++) {
      const t = i / (rows + 1), half = z.w * 0.3 * (z.round ? Math.sqrt(Math.max(0, 1 - (2 * t - 1) ** 2)) : 1), q = half / 2;
      d += `M${z.x + z.w / 2 - half} ${z.y + z.l * t}q${q / 2} ${-q * 0.35} ${q} 0t${q} 0t${q} 0t${q} 0`;
    }
    return zoneBox(z, "zn-body", 0, 3 * u, `fill="var(--paving)"`) + zoneBox(z, "", 2 * u, 2 * u, `fill="var(--water)"`)
      + `<path class="zn-waves" d="${d}" fill="none" stroke="var(--water-2)" stroke-width="${u * 0.9}" stroke-linecap="round"/>`;
  }
  if (z.kind === "deck") {
    let d = "";
    const step = Math.max(50, z.w / 12, z.l / 12);
    if (!z.round) {
      for (let x = step; x < z.w - step * 0.2; x += step) d += `M${z.x + x} ${z.y}v${z.l}`;
      for (let y = step; y < z.l - step * 0.2; y += step) d += `M${z.x} ${z.y + y}h${z.w}`;
    }
    return zoneBox(z, "zn-body", 0, u, `fill="var(--paving)" stroke="var(--paving-2)" stroke-width="${u * 0.7}"`) + `<path d="${d || "M0 0"}" stroke="var(--paving-2)" stroke-width="${u * 0.6}"/>`;
  }
  if (z.kind === "path") {
    const tall = z.l >= z.w, long = tall ? z.l : z.w, wide = tall ? z.w : z.l;
    const n = clamp(Math.round(long / Math.max(wide * 0.8, 1)), 1, 14);
    let s = `<rect class="zn-body" x="${z.x}" y="${z.y}" width="${z.w}" height="${z.l}" fill="transparent"/>`;
    for (let i = 0; i < n; i++) {
      const mid = ((i + 0.5) / n) * long, a = wide * 0.42, b = (long / n) * 0.4;
      const [cx, cy, rx, ry] = tall ? [z.x + wide / 2, z.y + mid, a, b] : [z.x + mid, z.y + wide / 2, b, a];
      s += `<rect x="${cx - rx}" y="${cy - ry}" width="${2 * rx}" height="${2 * ry}" rx="${Math.min(rx, ry) * 0.5}" fill="var(--paving)" stroke="var(--paving-2)" stroke-width="${u * 0.5}"/>`;
    }
    return s;
  }
  if (z.kind === "build") {
    const k = Math.min(z.w, z.l) / 2, x2 = z.x + z.w, y2 = z.y + z.l, ax = z.x + k, ay = z.y + k, bx = x2 - k, by = y2 - k;
    return zoneBox(z, "zn-body", 0, u, `fill="var(--roof)" stroke="var(--roof-2)" stroke-width="${u}"`)
      + `<path d="M${z.x} ${z.y}L${ax} ${ay}M${x2} ${y2}L${bx} ${by}M${ax} ${ay}L${bx} ${by}M${z.x} ${y2}L${ax} ${by}M${x2} ${z.y}L${bx} ${ay}" fill="none" stroke="var(--roof-2)" stroke-width="${u * 0.8}"/>`;
  }
  if (z.kind === "bed") return zoneBox(z, "zn-body", u, 3 * u, `fill="var(--dirt)" fill-opacity=".45" stroke="var(--bed-edge)" stroke-width="${u}"`);
  // cut off the plot: nothing there but a place to grab it
  return `<rect class="zn-body zn-cut" x="${z.x}" y="${z.y}" width="${z.w}" height="${z.l}" stroke-width="${u * 0.7}" stroke-dasharray="${3 * u} ${3 * u}"/>`;
}
function groundSVG(px, scale) {
  const u = 1.5 * px, d = softPath(plotLoops(), 8 * px);
  const whole = `x="0" y="0" width="${space.w}" height="${space.l}"`;
  let s = "";
  const zone = (z) => {
    const k = ZONE_KINDS[z.kind];
    let g = `<g class="zn zn-${z.kind}${selectedZone === z.id ? " on" : ""}" data-zid="${z.id}" tabindex="0" role="button" aria-label="${k.name} de ${fmtM(z.w)} por ${fmtM(z.l)} metros. Enter para editar, flechas para mover">${zoneBody(z, u)}`;
    if (selectedZone === z.id) g += zoneBox(z, "zn-sel", -2 * px, 4 * px, `fill="none" stroke-width="${2 * px}"`);
    if (z.kind !== "bed" && z.kind !== "path" && k.name.length * 5.8 < z.w * scale - 8 && z.l * scale > 26
      && (z.kind !== "out" || !under(z).length)) {
      g += `<text class="zn-tag" x="${z.x + z.w / 2}" y="${z.y + z.l - 8 * px}" font-size="${10 * px}" stroke-width="${3 * px}" text-anchor="middle">${z.kind === "out" ? "Fuera del terreno" : k.name}</text>`;
    }
    return g + `</g>`;
  };
  s += zones.filter((z) => z.kind === "out").map(zone).join("");
  s += `<path d="${d}" fill-rule="evenodd" fill="var(--bed)"/>`;
  s += `<g clip-path="url(#bed-clip)">`;
  if (space.cell * scale >= 5) s += `<rect ${whole} fill="url(#gn)"/>`;
  s += `<rect ${whole} fill="url(#gM)"/>`;
  s += zones.filter((z) => z.kind !== "out").map(zone).join("") + `</g>`;
  return s + `<path class="plot-edge" d="${d}" fill="none" stroke="var(--bed-edge)" stroke-width="${1.5 * px}"/>`;
}
function zoneGripSVG(px) {
  const z = selectedZone != null ? zoneById(selectedZone) : null;
  if (!z) return "";
  return `<g class="shd-grip zn-grip" data-zid="${z.id}" transform="translate(${z.x + z.w} ${z.y + z.l})"><circle r="${22 * px}" fill="transparent"/><circle r="${7 * px}" class="shd-grip-dot" stroke-width="${1.6 * px}"/></g>`;
}

/* ---------- sun map: hours of direct sun over the whole bed ---------- */
/* Walls, roofs, trees and shade cloths drawn on the plan, plus the plants
   taller than a person, hour by hour with the plan's own sun. The words of
   the plant cards, with full sun split in two: a tall tree takes a few hours
   from the ground around it and still leaves more than 6. */
const SUN_OPEN_SLACK = 2.5; // hours lost that still count as sun all day
const SUN_BANDS = [["full", Infinity, "Sol casi todo el día", "sin sombra que se note"], ["some", 6, "Un rato de sombra", "6 h de sol o más"], ["partial", 3, "Media sombra", "3 a 6 h"], ["shade", 0, "Sombra", "menos de 3 h"]];
function sunCasters() {
  return [...shades, ...space.plants.filter(isTall).map((p) => {
    const k = sizeNow(p), w = p.sx * k, l = p.sy * k;
    // leafy down to its own ground: what is under it is in the shade
    return { uid: p.uid, kind: "tree", base: 0, x: p.x - w / 2, y: p.y - l / 2, w, l, h: p.h * k };
  })];
}
function sunMapSVG(px) {
  const cell = Math.max(space.w, space.l) / 30, ori = space.orientation_deg || 0;
  const things = sunCasters(), hours = [];
  for (let h = 4; h < 23; h++) {
    const { elev, az } = sunAtClock(h + 0.5);
    if (elev > 0.5) hours.push({ h, sh: things.filter((o) => o.kind !== "cloth" && o.h > 0).map((o) => [o, shadowVector(o.h, elev, az, ori)]) });
  }
  const cloths = things.filter((o) => o.kind === "cloth");
  const d = { full: "", some: "", partial: "", shade: "" };
  const band = (sun) => (sun >= hours.length - SUN_OPEN_SLACK && sun > 0 ? "full" : SUN_BANDS.find((b) => sun >= b[1])[0]);
  for (let y = 0; y < space.l; y += cell) for (let x = 0; x < space.w; x += cell) {
    const cx = x + cell / 2, cy = y + cell / 2;
    let sun = 0;
    for (const { h, sh } of hours) {
      let f = sh.some(([o, v]) => inShadow(o, cx, cy, v[0], v[1])) ? 0 : 1;
      for (const o of cloths) if (f && h >= o.from && h < o.to && cx >= o.x && cx <= o.x + o.w && cy >= o.y && cy <= o.y + o.l) f *= 1 - o.pct / 100;
      sun += f;
    }
    d[band(sun)] += `M${x.toFixed(1)} ${y.toFixed(1)}h${cell.toFixed(1)}v${cell.toFixed(1)}h${(-cell).toFixed(1)}z`;
  }
  return `<g class="sun-map" clip-path="url(#bed-clip)"><filter id="sm-blur"><feGaussianBlur stdDeviation="${(cell * 0.7).toFixed(2)}"/></filter><g filter="url(#sm-blur)">${SUN_BANDS.map(([k]) => `<path class="sm-${k}" d="${d[k]}"/>`).join("")}</g></g>`;
}
function sunMapHTML() {
  if (!sunMapOn) return "";
  return `<section class="sun-legend glass" aria-label="Mapa de sol"><div class="sp-head"><h2>Mapa de sol</h2><button class="icon-btn" data-act="sun-map" aria-label="Cerrar el mapa de sol">${icon("x")}</button></div>
    <ul>${SUN_BANDS.map(([k, , name, hrs]) => `<li><i class="sm-${k}"></i><b>${name}</b><span>${hrs}</span></li>`).join("")}</ul>
    ${sunCasters().length ? `<p class="hint">Horas de sol directo por día ${state.sun.season_label}, según las paredes, techos, árboles y plantas altas de tu plano.</p>`
      : `<p class="hint">Todavía no hay nada que dé sombra en el plano. Si tenés una medianera o un árbol cerca, dibujalos.</p><button class="chip shd-add" data-act="shade-new">${icon("plus", "sm")}Agregar una sombra</button>`}
    ${sunPlaceHTML()}
    <button class="chip" data-act="sun-open">${icon("play", "sm")}Ver la sombra hora por hora</button></section>`;
}
/* The shade depends on where the plot is and which way it faces: ask it here,
   next to the drawing it changes. The zone belongs to the account, so saving
   it reloads the page with the map still open. */
const SIDES = [[0, "Al norte"], [45, "Al noreste"], [90, "Al este"], [135, "Al sureste"], [180, "Al sur"], [225, "Al suroeste"], [270, "Al oeste"], [315, "Al noroeste"]];
function sunPlaceHTML() {
  const { zone, zones: list, action } = state.place;
  const ori = space.orientation_deg, near = (Math.round((ori || 0) / 45) % 8) * 45;
  return `<form class="sun-place" method="post" action="${action}">
      <input type="hidden" name="csrfmiddlewaretoken" value="${esc(csrf)}"><input type="hidden" name="next" value="${esc(location.pathname)}?vista=sol">
      <label for="sun-zone">¿En qué zona estás?</label>
      <select id="sun-zone" name="zone" class="input">${zone ? "" : `<option value="">Elegí tu zona</option>`}${list.map(([v, n]) => `<option value="${esc(v)}"${v === zone ? " selected" : ""}>${esc(n)}</option>`).join("")}</select>
      <label for="sun-side">¿Hacia dónde mira el borde de arriba del plano?</label>
      <select id="sun-side" class="input">${SIDES.map(([v, n]) => `<option value="${v}"${v === near ? " selected" : ""}>${n}</option>`).join("")}</select>
      <p class="hint">¿No sabés? Al mediodía, en Argentina, el sol está del lado norte.</p>
    </form>`;
}
document.addEventListener("change", (e) => {
  if (e.target.id === "sun-zone" && e.target.value) {
    if (offline()) { blockEdit(); return; }
    e.target.form.submit();
  }
  if (e.target.id === "sun-side") {
    if (offline()) { blockEdit(); drawSpace({ keepSheet: true }); return; }
    fail(async () => {
      applyResponse(await api(`/editar/`, "PATCH", { orientation: +e.target.value }));
      drawSpace({ keepSheet: true });
      $("#sun-side")?.focus({ preventScroll: true });
      toast("Listo, recalculamos la sombra");
    });
  }
});
function setSunMap(on) {
  sunMapOn = on;
  if (on) { viewMode = "top"; quitSunMode(); }
  drawSpace({ keepSheet: true });
  const b = $("#sunmap-btn"); if (b) b.setAttribute("aria-pressed", on);
}

/* ---------- sun path (S7b): the shade sweeps across the bed ---------- */
/* "Amanecer -> Mediodía -> Atardecer": the sun walks a track around the
   plan at its compass bearing while the walls' and trees' shadows sweep
   the bed hour by hour; pause on a time to see which plants are in shade.
   Reduced motion steps an hour at a time instead of gliding. */
const SUN_DAY_MS = 9000; // a whole day, sunrise to sunset, while playing
let sunGeom = null; // {B, px} of the last render, for per-frame painting
let sunAnim = null; // {raf} while gliding, {timer} while stepping
let sunStatusT = 0;

// unit vector toward the sun on the plan (top edge faces orientation_deg)
function sunDir(az) {
  const a = (az - (space.orientation_deg || 0)) * D2R;
  return [Math.sin(a), -Math.cos(a)];
}
// a point on a rounded track just outside the drawn world, along the sun's bearing
function sunTrackPoint(az, B, px) {
  const cx = (B.x0 + B.x1) / 2, cy = (B.y0 + B.y1) / 2;
  const hx = (B.x1 - B.x0) / 2 + SUN_RING * 0.8 * px, hy = (B.y1 - B.y0) / 2 + SUN_RING * 0.8 * px;
  const [ux, uy] = sunDir(az);
  const r = 1 / Math.pow(Math.pow(Math.abs(ux) / hx, 6) + Math.pow(Math.abs(uy) / hy, 6), 1 / 6);
  return [cx + ux * r, cy + uy * r];
}
function sunPathSVG(px, B) {
  sunGeom = { B, px };
  const pts = [];
  for (let t = SUNRISE; t <= SUNSET + 1e-6; t += 0.1) pts.push(sunTrackPoint(sunAtClock(Math.min(t, SUNSET)).az, B, px));
  const d = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");
  const [rx, ry] = pts[0], [sx, sy] = pts.at(-1);
  const lbl = (x, y, t) => `<text class="sun-end" x="${x.toFixed(1)}" y="${(y - 12 * px).toFixed(1)}" font-size="${9.5 * px}" stroke-width="${3 * px}" text-anchor="middle">${t}</text>`;
  let rays = "";
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    rays += `M${(Math.cos(a) * 10 * px).toFixed(2)} ${(Math.sin(a) * 10 * px).toFixed(2)}L${(Math.cos(a) * 13.5 * px).toFixed(2)} ${(Math.sin(a) * 13.5 * px).toFixed(2)}`;
  }
  return `<g class="sun-path" aria-hidden="true"><path class="sun-track" d="${d}" stroke-width="${1.5 * px}" stroke-dasharray="${2 * px} ${5 * px}"/>`
    + `${lbl(rx, ry, "Amanecer")}${lbl(sx, sy, "Atardecer")}`
    + `<g class="sun-marker" id="sun-marker"><circle class="sun-glow" r="${15 * px}"/><path class="sun-rays" d="${rays}" stroke-width="${1.6 * px}"/><circle class="sun-disc" r="${7.5 * px}"/></g></g>`;
}

const COMPASS = ["al norte", "al noreste", "al este", "al sureste", "al sur", "al suroeste", "al oeste", "al noroeste"];
/* Plants whose centre sits in a wall's or tree's shadow at a clock hour. */
function plantsInShadeAt(t) {
  const { list } = solidShadows(t);
  return space.plants.filter((p) => list.some(({ sh, d }) => sh.uid !== p.uid && inShadow(sh, p.x, p.y, d[0], d[1])));
}
function sunStatus(t) {
  const { elev, az } = sunAtClock(t);
  if (elev <= 0.5) return `A las ${clockLabel(t)} el sol ya se escondió.`;
  const where = COMPASS[Math.round(az / 45) % 8];
  const high = elev > 55 ? "bien alto" : elev > 25 ? "a media altura" : "bajo";
  const names = [...new Set(plantsInShadeAt(t).map((p) => cat(p).name))];
  const list = names.length > 1 ? `${names.slice(0, -1).join(", ")} y ${names.at(-1)}` : names[0];
  return `A las ${clockLabel(t)} el sol está ${high}, ${where}. ${names.length ? `A la sombra: ${list}.` : "Todas las plantas están al sol."}`;
}
/* One frame: shadows, the sun on its track, plants in shade, the clock. */
function paintSun(t) {
  sunClock = clamp(t, SUNRISE, SUNSET);
  const svg = $("#stage svg");
  if (!svg || !sunGeom) return;
  const sol = svg.querySelector("#sun-shadows"); if (sol) sol.innerHTML = solidShadowsSVG(sunClock);
  const ps = svg.querySelector("#plant-shadows");
  if (ps) ps.innerHTML = space.plants.map((p) => shadeFor(p, sunClock - (SOLAR_NOON - 12))).join("");
  const { elev, az } = sunAtClock(sunClock);
  const [mx, my] = sunTrackPoint(az, sunGeom.B, sunGeom.px);
  const mk = svg.querySelector("#sun-marker");
  if (mk) { mk.setAttribute("transform", `translate(${mx.toFixed(1)} ${my.toFixed(1)}) scale(${(0.75 + 0.35 * Math.sin(Math.max(elev, 0) * D2R)).toFixed(3)})`); mk.style.opacity = elev > 0.5 ? 1 : 0.4; }
  const shaded = new Set(plantsInShadeAt(sunClock).map((p) => p.uid));
  svg.querySelectorAll(".pl").forEach((g) => g.classList.toggle("in-shade", shaded.has(+g.dataset.uid)));
  const hr = Math.floor(sunClock);
  svg.querySelectorAll(".shd-cloth").forEach((g) => {
    const c = shadeById(+g.dataset.sid);
    g.classList.toggle("off", !!c && !(c.from <= hr && hr < c.to));
  });
  const clock = $("#sun-clock"); if (clock) clock.textContent = clockLabel(sunClock);
  const range = $("#sun-time");
  if (range && document.activeElement !== range) range.value = String(sunClock);
  if (range) range.setAttribute("aria-valuetext", `${clockLabel(sunClock)}, ${COMPASS[Math.round(az / 45) % 8]}`);
}
function announceSun() {
  clearTimeout(sunStatusT);
  sunStatusT = setTimeout(() => { const st = $("#sun-status"); if (st && sunClock != null) st.textContent = sunStatus(sunClock); }, 200);
}
function setPlayBtn(on) {
  const b = $('[data-act="sun-play"]');
  if (!b) return;
  b.setAttribute("aria-pressed", on);
  b.setAttribute("aria-label", on ? "Pausar el recorrido del sol" : "Ver el recorrido del sol");
  b.innerHTML = icon(on ? "pause" : "play");
}
function stopSun() {
  if (sunAnim?.raf) cancelAnimationFrame(sunAnim.raf);
  if (sunAnim?.timer) clearInterval(sunAnim.timer);
  sunAnim = null;
  setPlayBtn(false);
  announceSun();
}
function playSun() {
  if (sunClock == null) return;
  if (sunClock >= SUNSET - 0.05) paintSun(SUNRISE);
  setPlayBtn(true);
  const st = $("#sun-status"); if (st) st.textContent = "";
  if (reduceMotion()) {
    // no glide: jump an hour at a time, on the hour
    sunAnim = { timer: setInterval(() => {
      const next = Math.min(Math.floor(sunClock) + 1, SUNSET);
      paintSun(next);
      if (next >= SUNSET) stopSun();
    }, 1000) };
    return;
  }
  const from = sunClock, t0 = performance.now(), span = SUNSET - SUNRISE;
  const step = (now) => {
    const t = from + ((now - t0) / SUN_DAY_MS) * span;
    paintSun(t);
    if (t >= SUNSET || !$("#stage svg")) { stopSun(); return; }
    sunAnim = { raf: requestAnimationFrame(step) };
  };
  sunAnim = { raf: requestAnimationFrame(step) };
}
/* Enter the sun path from "Ver sombras" or a wall's sheet: start at
   sunrise and play once, so the sweep is the first thing seen. */
function startSunPath() {
  closeSheet(true);
  if (viewMode !== "top") viewMode = "top";
  sunMapOn = false; $("#sunmap-btn")?.setAttribute("aria-pressed", "false");
  sunClock = SUNRISE;
  drawSpace();
  $(".sun-player")?.scrollIntoView({ block: "nearest", behavior: reduceMotion() ? "auto" : "smooth" });
  playSun();
}
function quitSunMode() {
  if (sunAnim?.raf) cancelAnimationFrame(sunAnim.raf);
  if (sunAnim?.timer) clearInterval(sunAnim.timer);
  sunAnim = null;
  sunClock = null;
  sunGeom = null;
}
function endSunPath() {
  quitSunMode();
  drawSpace();
}
function sunPlayerHTML() {
  if (sunClock == null) return "";
  const pct = ((SOLAR_NOON - SUNRISE) / (SUNSET - SUNRISE)) * 100;
  return `<section class="sun-player glass" aria-label="Cómo se mueve la sombra">
    <div class="sp-head"><h2>Cómo se mueve la sombra</h2><button class="icon-btn" data-act="sun-close" aria-label="Cerrar el recorrido del sol">${icon("x")}</button></div>
    <div class="sp-row">
      <button class="sp-play" data-act="sun-play" aria-pressed="${!!sunAnim}" aria-label="${sunAnim ? "Pausar el recorrido del sol" : "Ver el recorrido del sol"}">${icon(sunAnim ? "pause" : "play")}</button>
      <input type="range" id="sun-time" min="${Math.ceil(SUNRISE * 4) / 4}" max="${Math.floor(SUNSET * 4) / 4}" step="0.25" value="${sunClock}" aria-label="Hora del día">
      <output id="sun-clock" class="mono num" for="sun-time">${clockLabel(sunClock)}</output>
    </div>
    <div class="sp-marks" aria-hidden="true"><span>Amanecer ${clockLabel(SUNRISE)}</span><span class="sp-noon" style="left:${pct.toFixed(1)}%">Mediodía ${clockLabel(SOLAR_NOON)}</span><span>Atardecer ${clockLabel(SUNSET)}</span></div>
    <p class="sp-status" id="sun-status" aria-live="polite">${sunAnim ? "" : esc(sunStatus(sunClock))}</p>
  </section>`;
}

/* "Ver sombras" on: each plant under a shade shows its sun hours. */
function sunHourTags(px) {
  let s = "";
  for (const p of space.plants) {
    const h = sunHours[p.uid];
    if (!h || !h.covered) continue;
    const ok = h.effective >= h.min;
    const t = `${fmtH(h.effective)} h de sol`;
    const w = (t.length * 5.4 + 12) * px, y = p.y + Math.max(p.sy / 2, 9 * px) + 4 * px;
    s += `<g class="sun-tag ${ok ? "ok" : "low"}" transform="translate(${p.x - w / 2} ${y})"><rect width="${w}" height="${15 * px}" rx="${7.5 * px}"/><text x="${w / 2}" y="${10.8 * px}" font-size="${9.5 * px}" text-anchor="middle">${t}</text></g>`;
  }
  return s;
}

/* Sun at this spot, hour by hour: a strip a beginner reads at a glance. */
function sunHereHTML(uid) {
  const h = sunHours[uid];
  if (!h) return "";
  const ok = h.effective >= h.min;
  const shadeH = h.light.filter((f) => f === 0).length;
  const cells = h.light.map((f, i) => `<i class="${f >= 1 ? "sun" : f > 0 ? "half" : "none"}" style="--f:${f}" title="${h.start + i} h"></i>`).join("");
  const parts = [`${h.direct} h de sol directo`];
  if (h.under_cloth) parts.push(`${h.under_cloth} h bajo media sombra`);
  if (shadeH) parts.push(`${shadeH} h a la sombra`);
  const mid = Math.round((h.start + h.end) / 2);
  return `<div class="sun-here">
    <div class="sun-head"><b>Sol acá: unas ${fmtH(h.effective)} h</b><span class="pill ${ok ? "good" : "warn"}">${ok ? "Le alcanza" : "Le falta sol"}</span></div>
    <div class="hour-strip" role="img" aria-label="De ${h.start} a ${h.end} h: ${parts.join(", ")}" style="--n:${h.light.length}">${cells}</div>
    <div class="hour-axis" aria-hidden="true"><span>${h.start} h</span><span>${mid} h</span><span>${h.end} h</span></div>
    <p class="sun-need">Necesita ${h.min === h.ideal ? `${fmtH(h.min)} h` : `entre ${fmtH(h.min)} y ${fmtH(h.ideal)} h`} de sol. ${parts.join(" · ")}.</p>
  </div>`;
}

const potGlyph = (rect) => `<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" style="flex:none">${rect ? `<rect x="1.5" y="3.5" width="13" height="9" rx="1.5"` : `<circle cx="8" cy="8" r="6.5"`} fill="var(--pot-soil)" stroke="var(--pot)" stroke-width="2"/></svg>`;

/* ---------- API ---------- */
const csrf = document.querySelector('meta[name="csrf"]').content;
const base = `/api/espacios/${space.id}`;

async function api(path, method = "GET", body) {
  const res = await fetch(base + path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data = {};
  try { data = await res.json(); } catch (e) { /* empty body */ }
  if (!res.ok) throw Object.assign(new Error(data.error || "Algo salió mal. Probá de nuevo."), { fields: data.fields });
  return data;
}

/* uid -> worst non-good severity, for badge rendering and for diffing
   flags before/after a mutation (a cleared flag = a resolved issue). */
function flagMap(list) {
  const m = {};
  for (const it of list) {
    if (it.sev === "good") continue;
    for (const u of [it.a, it.b]) m[u] = m[u] === "crit" ? "crit" : it.sev;
  }
  return m;
}

function applyResponse(res) {
  if (res.issues) {
    const before = flagMap(issues);
    issues = res.issues;
    const after = flagMap(issues);
    resolvedUids = new Set(
      Object.keys(before)
        .map(Number)
        .filter((u) => after[u] == null && plantByUid(u)),
    );
  }
  if (res.stats) stats = res.stats;
  if (res.sun_hours) sunHours = res.sun_hours;
  if (res.zones) zones = res.zones; // resizing the space moves them
  if (res.shade) {
    const i = shades.findIndex((x) => x.id === res.shade.id);
    if (i >= 0) shades[i] = res.shade; else shades.push(res.shade);
  }
  if (res.zone) {
    const i = zones.findIndex((x) => x.id === res.zone.id);
    if (i >= 0) zones[i] = res.zone; else zones.push(res.zone);
  }
  if (res.space) Object.assign(space, res.space);
  if (res.placement) {
    const i = space.plants.findIndex((p) => p.uid === res.placement.uid);
    if (i >= 0) space.plants[i] = res.placement; else space.plants.push(res.placement);
  }
  drawSpace({ keepSheet: true });
  rootsData = null; // positions/depths may have changed
}

async function fail(fn) {
  try { await fn(); } catch (e) { toast(e.message || "Algo salió mal."); drawSpace({ keepSheet: true }); }
}

/* Offline rule (F3): looking works from cache, but every edit waits for
   the signal to come back — there is no sync queue, so nothing is applied
   locally that the server cannot confirm. */
const OFFLINE_MSG = "Estás sin conexión. Podés mirar tu espacio, pero los cambios esperan a que vuelva la señal.";
const offline = () => !navigator.onLine;
function blockEdit() { toast(OFFLINE_MSG); drawSpace({ keepSheet: true }); }

/* ---------- history ---------- */
function pushPatch(p) {
  history.push({ t: "patch", uid: p.uid, before: snapshot(p) });
}
const snapshot = (p) => ({ x: p.x, y: p.y, sx: p.sx, sy: p.sy, h: p.h, pot: p.pot, pot_shape: p.pot_shape, count: p.count, planted: p.planted, stage_own: p.stage_own });
async function undo() {
  const h = history[history.length - 1];
  if (!h) return;
  // Offline: keep the entry. Popping it would silently lose the only record
  // of what to send when the signal comes back.
  if (offline()) { toast(OFFLINE_MSG); return; }
  history.pop();
  updateUndoBtn();
  const restore = (e) => { history.push(h); updateUndoBtn(); throw e; };
  if (h.t === "patch") {
    const p = plantByUid(h.uid); if (!p) return;
    const after = snapshot(p);
    await fail(async () => {
      try {
        Object.assign(p, h.before);
        applyResponse(await api(`/plantas/${h.uid}/`, "PATCH", h.before));
      } catch (e) { Object.assign(p, after); restore(e); }
    });
    toast("Cambio deshecho");
  } else if (h.t === "created") {
    await fail(async () => {
      try {
        applyResponse(await api(`/plantas/${h.uid}/`, "DELETE"));
        space.plants = space.plants.filter((p) => p.uid !== h.uid);
        drawSpace({ keepSheet: true });
      } catch (e) { restore(e); }
    });
    toast("Planta quitada");
  } else if (h.t === "removed") {
    await fail(async () => {
      try {
        const res = await api(`/plantas/`, "POST", { pid: h.data.pid, x: h.data.x, y: h.data.y, sx: h.data.sx, sy: h.data.sy, h: h.data.h, pot: h.data.pot, pot_shape: h.data.pot_shape, count: h.data.count, planted_at: h.data.planted, stage_own: h.data.stage_own });
        applyResponse(res);
      } catch (e) { restore(e); }
    });
    toast("Planta recuperada");
  } else if (h.t === "shade-patch") {
    const sh = shadeById(h.id); if (!sh) return;
    const after = { ...sh };
    await fail(async () => {
      try {
        Object.assign(sh, h.before);
        applyResponse(await api(`/sombras/${h.id}/`, "PATCH", h.before));
      } catch (e) { Object.assign(sh, after); restore(e); }
    });
    toast("Cambio deshecho");
  } else if (h.t === "shade-created") {
    await fail(async () => {
      try {
        applyResponse(await api(`/sombras/${h.id}/`, "DELETE"));
        shades = shades.filter((x) => x.id !== h.id);
        if (selectedShade === h.id) { selectedShade = null; closeSheet(true); }
        drawSpace({ keepSheet: true });
      } catch (e) { restore(e); }
    });
    toast("Sombra quitada");
  } else if (h.t === "shade-removed") {
    const d = h.data;
    await fail(async () => {
      try {
        applyResponse(await api(`/sombras/`, "POST", { kind: d.kind, x: d.x, y: d.y, w: d.w, l: d.l, from: d.from, to: d.to, pct: d.pct, ...(d.h ? { h: d.h } : {}) }));
      } catch (e) { restore(e); }
    });
    toast("Sombra recuperada");
  } else if (h.t === "zone-patch") {
    const z = zoneById(h.id); if (!z) return;
    const after = { ...z };
    await fail(async () => {
      try {
        Object.assign(z, h.before);
        applyResponse(await api(`/zonas/${h.id}/`, "PATCH", h.before));
      } catch (e) { Object.assign(z, after); restore(e); }
    });
    toast("Cambio deshecho");
  } else if (h.t === "zone-created") {
    await fail(async () => {
      try {
        const res = await api(`/zonas/${h.id}/`, "DELETE");
        zones = zones.filter((x) => x.id !== h.id);
        if (selectedZone === h.id) { selectedZone = null; closeSheet(true); }
        applyResponse(res);
      } catch (e) { restore(e); }
    });
    toast("El terreno quedó como antes");
  } else if (h.t === "zone-removed") {
    const { id, ...z } = h.data;
    await fail(async () => {
      try { applyResponse(await api(`/zonas/`, "POST", z)); } catch (e) { restore(e); }
    });
    toast(`Volvió ${ZONE_KINDS[z.kind].the}`);
  }
}
function updateUndoBtn() { const b = $("#undo-btn"); if (b) b.disabled = !history.length; }

/* ---------- problem zones ---------- */
/* WHERE the problem is, drawn on the bed: for a two-plant issue (too
   close, competing roots, allelopathy...) the overlap of their footprints
   — each grown by a margin so a near miss still shows — is hatched; a
   one-plant issue (sun, soil, invasive) hatches that plant's footprint
   ring. Lives in .issue-layer, so it fades out while dragging. */
const ZONE_GROW = 1.18;
const zoneIssues = () => issues.filter((it) => it.sev !== "good" && plantByUid(it.a) && plantByUid(it.b));
const zPlot = (p, k = ZONE_GROW) => plotAttrs(p.sx * k, p.sy * k, p.x, p.y);
function issueZoneClips() {
  let s = "";
  zoneIssues().forEach((it, i) => {
    if (it.a !== it.b) s += `<clipPath id="izc${i}"><rect ${zPlot(plantByUid(it.a))}/></clipPath>`;
  });
  return s;
}
function issueZones(px) {
  let s = "";
  zoneIssues().forEach((it, i) => {
    const k = it.sev === "crit" ? "c" : "w";
    const col = it.sev === "crit" ? "var(--crit)" : "var(--warn)";
    const A = plantByUid(it.a), B = plantByUid(it.b);
    let zone;
    if (it.a === it.b) {
      zone = `<rect ${zPlot(A, 1.1)} fill="url(#iz-${k})" stroke="${col}" stroke-width="${1.2 * px}" stroke-dasharray="${4 * px} ${3 * px}"/>`;
    } else {
      const ra = Math.max(A.sx, A.sy) / 2, rb = Math.max(B.sx, B.sy) / 2;
      const d = Math.hypot(B.x - A.x, B.y - A.y);
      if (d < (ra + rb) * ZONE_GROW) {
        // footprints (nearly) touch: hatch their shared lens
        zone = `<rect ${zPlot(B)} clip-path="url(#izc${i})" fill="url(#iz-${k})" stroke="${col}" stroke-width="${1.5 * px}"/>`;
      } else {
        // apart (e.g. a spreader's roots reaching over): hatch the band
        // of soil between the two footprints
        const ang = (Math.atan2(B.y - A.y, B.x - A.x) * 180 / Math.PI).toFixed(2);
        const w = Math.min(ra, rb) * 1.1, len = d - ra - rb + w;
        zone = `<rect x="${A.x + ra - w / 2}" y="${A.y - w / 2}" width="${Math.max(len, w)}" height="${w}" rx="${w / 2}" transform="rotate(${ang} ${A.x} ${A.y})" fill="url(#iz-${k})" stroke="${col}" stroke-width="${1.2 * px}" stroke-dasharray="${4 * px} ${3 * px}"/>`;
      }
    }
    s += `<g class="issue-zone">${zone}</g>`;
  });
  return s;
}

/* ---------- top view ---------- */
/* The drawn world: the bed plus any wall or tree standing off it (S7b). */
function planBounds() {
  let x0 = 0, y0 = 0, x1 = space.w, y1 = space.l;
  for (const sh of shades) {
    x0 = Math.min(x0, sh.x); y0 = Math.min(y0, sh.y);
    x1 = Math.max(x1, sh.x + sh.w); y1 = Math.max(y1, sh.y + sh.l);
  }
  return { x0, y0, x1, y1 };
}
const SUN_RING = 40; // px around the plan for the sun's path (sun mode)

function sandboxSVG(scale) {
  const ring = sunClock != null ? SUN_RING : 0;
  const pad = { l: (26 + ring) / scale, t: (22 + ring) / scale, r: (4 + ring) / scale, b: (4 + ring) / scale };
  const W = space.w, L = space.l;
  const B = planBounds();
  const vbW = B.x1 - B.x0 + pad.l + pad.r, vbH = B.y1 - B.y0 + pad.t + pad.b;
  const px = 1 / scale;
  const showMinor = space.cell * scale >= 5;
  let s = `<svg xmlns="http://www.w3.org/2000/svg" class="${ring ? "sun-on " : ""}${sunMapOn ? "on-sun" : ""}" viewBox="${B.x0 - pad.l} ${B.y0 - pad.t} ${vbW} ${vbH}" width="${Math.round(vbW * scale)}" height="${Math.round(vbH * scale)}" role="group" aria-label="${esc(space.name)}, ${fmtM(W)} por ${fmtM(L)} metros, ${space.plants.length} plantas">`;
  s += `<defs>`;
  if (showMinor) s += `<pattern id="gn" width="${space.cell}" height="${space.cell}" patternUnits="userSpaceOnUse"><path d="M${space.cell} 0H0V${space.cell}" fill="none" stroke="var(--bed-line)" stroke-width="${px}"/></pattern>`;
  s += `<pattern id="gM" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M100 0H0V100" fill="none" stroke="var(--bed-major)" stroke-width="${px}"/></pattern>`;
  // problem-zone hatch (warn / crit): diagonal ink on a tinted ground
  for (const [k, col] of [["w", "var(--warn)"], ["c", "var(--crit)"]]) {
    s += `<pattern id="iz-${k}" width="${8 * px}" height="${8 * px}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="${8 * px}" height="${8 * px}" fill="${col}" fill-opacity=".10"/><path d="M0 0V${8 * px}" stroke="${col}" stroke-opacity=".55" stroke-width="${2.2 * px}"/></pattern>`;
  }
  s += issueZoneClips();
  s += shadeDefs(px);
  s += groundDefs(px);
  // a soft contact shadow under every plant drawing (S5): one gradient,
  // offset down-right like the light on the canopies (upper left)
  s += `<radialGradient id="pl-cast"><stop offset="0" stop-color="#000" stop-opacity=".5"/><stop offset=".62" stop-color="#000" stop-opacity=".2"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>`;
  s += `</defs>`;
  s += `<g id="ground">${groundSVG(px, scale)}</g>`;
  if (sunMapOn) s += sunMapSVG(px);
  const fs = 10 * px;
  // round-metre steps that never collide (S2): 44 px across, 28 px down
  const stepM = rulerStep(scale, 44);
  // rulers stay above / left of everything drawn, walls off the bed included
  for (let x = 0; x <= W; x += stepM) s += `<text class="ruler" x="${x}" y="${B.y0 - 8 * px}" font-size="${fs}" text-anchor="${x === 0 ? "start" : "middle"}">${x / 100}${x === 0 ? "" : " m"}</text>`;
  const stepY = rulerStep(scale, 28);
  for (let y = stepY; y <= L; y += stepY) s += `<text class="ruler" x="${B.x0 - 6 * px}" y="${y + 3.5 * px}" font-size="${fs}" text-anchor="end">${y / 100}</text>`;
  // north marker (rotated by the space's orientation)
  const northRot = -(space.orientation_deg || 0);
  s += `<g transform="translate(${W - 14 * px} ${14 * px}) rotate(${northRot})" opacity=".8"><circle r="${9 * px}" fill="var(--glass-strong)" stroke="var(--bed-edge)" stroke-width="${px}"/><path d="M0 ${-5 * px} L${3.2 * px} ${3 * px} L0 ${1.5 * px} L${-3.2 * px} ${3 * px}Z" fill="var(--soil)"/></g>`;
  s += `<text class="ruler" x="${W - 14 * px}" y="${34 * px}" font-size="${fs}" text-anchor="middle">N</text>`;

  // shadows of walls, roofs and trees: at the scrubbed hour in sun mode,
  // at solar noon with "Ver sombras" on (S7b); clipped to the bed
  const shadowClock = sunClock != null ? sunClock : prefs.showShadows ? SOLAR_NOON : null;
  s += `<g class="sun-shadows" id="sun-shadows" clip-path="url(#bed-clip)">${shadowClock != null ? solidShadowsSVG(shadowClock) : ""}</g>`;
  // hand-drawn shade sits on the ground, under every plant (S7)
  s += shadeObjectsSVG(px, scale);
  if (prefs.showShadows || sunClock != null) {
    s += `<g class="shade-layer" id="plant-shadows" opacity=".9">`;
    for (const p of space.plants) s += shadeFor(p, sunClock != null ? sunClock - (SOLAR_NOON - 12) : sunHour);
    s += `</g>`;
  }
  const flags = flagMap(issues);
  s += `<g class="issue-layer">`;
  s += issueZones(px);
  let pairIdx = 0;
  for (const it of issues) {
    const A = plantByUid(it.a), B = plantByUid(it.b);
    if (!A || !B || it.a === it.b) continue;
    const col = it.sev === "good" ? "var(--good)" : it.sev === "crit" ? "var(--crit)" : "var(--warn)";
    const dash = it.sev === "good" ? `${1 * px} ${4 * px}` : `${6 * px} ${4 * px}`;
    const line = `<line x1="${A.x}" y1="${A.y}" x2="${B.x}" y2="${B.y}" stroke="${col}" stroke-width="${2 * px}" stroke-dasharray="${dash}" stroke-linecap="round"`;
    const pkey = `${it.a}:${it.b}:${it.sev}`;
    if (seenPairs.has(pkey) || reduceMotion()) {
      s += `${line}/>`;
    } else {
      seenPairs.add(pkey);
      // reveal the line once from A to B: a clip rect grows along the
      // segment so the ink draws itself like a pencil stroke
      const dx = B.x - A.x, dy = B.y - A.y;
      const L = Math.hypot(dx, dy), ang = (Math.atan2(dy, dx) / D2R).toFixed(2);
      const id = `pc${pairIdx++}`;
      s += `<clipPath id="${id}"><g transform="rotate(${ang} ${A.x} ${A.y})"><rect class="pair-clip" x="${A.x}" y="${A.y - 5 * px}" width="${L + 4 * px}" height="${10 * px}" style="animation-delay:${(pairIdx * 70).toFixed(0)}ms"/></g></clipPath>`;
      s += `${line} clip-path="url(#${id})"/>`;
    }
  }
  s += `</g>`;
  // larger first so small ones stay on top
  const order = [...space.plants].sort((a, b) => b.sx * b.sy - a.sx * a.sy);
  const labels = [];
  const badges = []; // absolute badge boxes, so the label pass can avoid them
  const flaggedNow = new Set();
  let breatheN = 0;
  const settleAge = settleUid == null ? 0 : performance.now() - settleAt;
  const settling = settleUid != null && settleAge < SETTLE_MS;
  // a tree with something growing under it lets that something show through
  const shelters = (t) => space.plants.some((q) => q.h < t.h && underCanopy(t, q)
    && Math.abs(q.x - t.x) < (q.sx + t.sx) / 2 && Math.abs(q.y - t.y) < (q.sy + t.sy) / 2);
  for (const real of order) {
    // drawn footprint: the real one, grown to a visible minimum on huge
    // plans (S2) — labels, badges and rings all follow the drawn size
    const pin = 2 * markerRadius(real.sx, scale) > real.sx + 0.01 || 2 * markerRadius(real.sy, scale) > real.sy + 0.01;
    // still growing (S3): box, drawing and label take the size it has today
    const k = pin ? 1 : sizeNow(real);
    const p = { ...real, sx: 2 * markerRadius(real.sx, scale) * k, sy: 2 * markerRadius(real.sy, scale) * k };
    const c = cat(p);
    const flag = flags[p.uid];
    s += `<g class="pl${settling && settleUid === p.uid ? " settle" : ""}${shelters(real) ? " canopy" : ""}${real.h >= 250 ? " big" : ""}" data-uid="${p.uid}" transform="translate(${p.x} ${p.y})" tabindex="0" role="button" aria-label="${esc(c.name)}, ${real.sx} por ${real.sy} cm${p.pot ? `, en maceta de ${p.pot} cm` : ""}${p.ready ? ", lista para cosechar" : ""}${flag ? ", necesita atención" : ""}"><g class="pl-b"${settling && settleUid === p.uid ? ` style="animation-delay:${(-settleAge).toFixed(0)}ms"` : ""}>`;
    // small plants keep a finger-sized target, never past their adult size
    if (pin || k < 1) s += `<rect class="hit" ${plotAttrs(Math.max(p.sx, Math.min(real.sx, 36 * px)), Math.max(p.sy, Math.min(real.sy, 36 * px)))} fill="transparent"/>`;
    if (p.pot && !pin) s += potSVG(p, p.sx, p.sy, px);
    else s += `<rect class="body" ${plotAttrs(real.sx * k, real.sy * k)} fill="none" stroke="${c.color}" stroke-width="${1.2 * px}"/>`;
    // the room it will need as an adult, only while it is selected
    if (k < 1 && selected === p.uid) s += `<rect class="grow-adult" ${plotAttrs(real.sx, real.sy)} fill="none" stroke="${c.color}" stroke-opacity=".7" stroke-width="${1.2 * px}" stroke-dasharray="${3 * px} ${3 * px}"/>`;
    if (selected === p.uid) s += `<rect class="sel-ring" ${plotAttrs(p.sx + 8 * px, p.sy + 8 * px)} fill="none" stroke-width="${2 * px}"/>`;
    // the footprint pulses ONCE when a flag first appears — an expanding
    // ring, not a loop (emitted only for flags this session hasn't seen)
    if (flag && !seenBadges.has(`${p.uid}:${flag}`) && breatheN < 8) {
      s += `<rect class="breathe" fill="none" stroke="var(--${flag})" ${plotAttrs(p.sx + 6 * px, p.sy + 6 * px)} stroke-width="${2 * px}" style="animation-delay:${breatheN * 400}ms"/>`;
      breatheN++;
    }
    // the plant from the side (a crop: what you pick) at ~84% of its square —
    // never a letter: a beginner must read the plant, not an initial
    // (a fruit stops growing at a readable size: a peach as wide as its tree
    // looks like a giant peach)
    const row = plantRow(p.sx, p.sy, p.pot ? 1 : p.count, 11 * px);
    const mw = Math.min(row.cell * 0.84, c.icon?.svg ? 110 * px : Infinity);
    // a long row keeps its drawings even when it is too thin to touch
    const dot = pin && !(p.count > 1 && Math.max(real.sx, real.sy) * scale >= 36);
    if (dot) {
      // a map pin, not a footprint: the dot marks the spot, the outline on
      // top is the plant's real size
      s += `<circle class="pin" r="${4.5 * px}" fill="${c.color}" stroke="var(--paper)" stroke-width="${1.5 * px}"/>`;
      s += `<rect class="true-size" ${plotAttrs(real.sx, real.sy)} fill="none" stroke="${c.color}" stroke-width="${1.2 * px}"/>`;
    } else if (c.icon) {
      // a crop floats over its square; a plant brings the ground it stands on
      // a plant still growing brings the drawing of its stage
      const ic = p.icon || c.icon;
      for (const [ax, ay] of row.spots) {
        if (c.icon.svg) s += `<ellipse class="pl-cast" cx="${(ax + mw * 0.05).toFixed(2)}" cy="${(ay + mw * 0.09).toFixed(2)}" rx="${(mw * 0.52).toFixed(2)}" ry="${(mw * 0.48).toFixed(2)}" fill="url(#pl-cast)"/>`;
        s += `<svg class="art" x="${(ax - mw / 2).toFixed(2)}" y="${(ay - mw / 2).toFixed(2)}" width="${mw}" height="${mw}" viewBox="${ic.box}">${ic.svg || c.marker}</svg>`;
      }
    } else {
      s += `<ellipse class="pl-cast" cx="${(mw * 0.05).toFixed(2)}" cy="${(mw * 0.09).toFixed(2)}" rx="${(mw * 0.52).toFixed(2)}" ry="${(mw * 0.48).toFixed(2)}" fill="url(#pl-cast)"/>`;
      const r = Math.max(4.5 * px, Math.min(p.sx, p.sy) * 0.12);
      s += `<circle r="${r}" fill="${c.color}"/>`;
    }
    const wpx = Math.min(p.sx, p.sy) * scale;
    const label = c.name.length > 11 && wpx < 80 ? c.name.split(" ")[0] : c.name;
    labels.push({ p, label, flag, inside: !flag && wpx >= 30 });
    if (flag) {
      const fkey = `${p.uid}:${flag}`;
      flaggedNow.add(fkey);
      const popCls = seenBadges.has(fkey) ? "" : " pop";
      // on the square's top-right corner, clear of the drawing
      const bx = p.sx / 2 - BADGE_R * 0.2 * px, by = -p.sy / 2 + BADGE_R * 0.2 * px;
      badges.push({ x: p.x + bx, y: p.y + by, r: BADGE_R * px });
      s += `<g class="flag-badge${popCls}" transform="translate(${bx} ${by})"><circle r="${7 * px}" fill="var(--${flag})" stroke="var(--bed)" stroke-width="${1.5 * px}"/><path d="M0 ${-3.6 * px}V${0.8 * px}M0 ${3.2 * px}v${0.1 * px}" stroke="var(--paper)" stroke-width="${1.8 * px}" stroke-linecap="round"/></g>`;
    }
    if (p.ready) s += `<circle class="ready-dot" cx="${-p.sx / 2}" cy="${-p.sy / 2}" r="${5 * px}" fill="var(--good)" stroke="var(--bed)" stroke-width="${1.8 * px}"/>`;
    if (resolvedUids.has(p.uid)) {
      // a mutation cleared this plant's flag: the old badge shrinks away
      // and a green check sparkle confirms the fix
      const bx = p.sx / 2 - BADGE_R * 0.2 * px, by = -p.sy / 2 + BADGE_R * 0.2 * px;
      s += `<g class="resolved" transform="translate(${bx} ${by})"><g class="bye"><circle r="${7 * px}" fill="var(--warn)" stroke="var(--bed)" stroke-width="${1.5 * px}"/><path d="M0 ${-3.6 * px}V${0.8 * px}M0 ${3.2 * px}v${0.1 * px}" stroke="var(--paper)" stroke-width="${1.8 * px}" stroke-linecap="round"/></g><g class="spark"><circle r="${8.5 * px}" fill="var(--good)"/><circle r="${9.5 * px}" fill="none" stroke="var(--good)" stroke-width="${px}" class="spark-ring"/><path d="M${-3.4 * px} ${0.4 * px}L${-1.1 * px} ${2.8 * px}L${3.6 * px} ${-2.6 * px}" fill="none" stroke="var(--paper)" stroke-width="${1.8 * px}" stroke-linecap="round" stroke-linejoin="round"/></g></g>`;
    }
    s += `</g>`;
    s += `</g>`;
  }
  seenBadges = flaggedNow;
  // name labels (S5): each name takes the first free spot — inside its own
  // footprint when it fits, else in rows above or below the plant with a
  // leader line — that clears every other name, the attention badges and
  // the other plants' drawings. The selected plant, then flagged and bigger
  // plants choose first; a name with no free spot on a crowded plan is left
  // out (the plant still says it in its aria-label and on tap), never drawn
  // over another one.
  s += `<g class="lbl-layer" font-size="${10.5 * px}">`;
  const rowY = (p, r) => p.y - p.sy / 2 - (7 + r * 13) * px;
  const rowYBelow = (p, r) => p.y + p.sy / 2 + (14 + r * 13) * px;
  const lblBox = (cx, ly, lw) => ({ x0: cx - lw / 2, x1: cx + lw / 2, y0: ly - 10.5 * px, y1: ly + 2.5 * px });
  // a candidate label box (cx, baseline ly, width lw) must also clear the
  // flag badges — a badge at a footprint's top-right edge can reach the
  // label band of a neighbouring plant
  const hitBadge = (cx, ly, lw) => badges.some((b) =>
    cx + lw / 2 > b.x - b.r - 2 * px && cx - lw / 2 < b.x + b.r + 2 * px &&
    ly + 3 * px > b.y - b.r - 2 * px && ly - 11 * px < b.y + b.r + 2 * px);
  const taken = []; // boxes of names already placed
  const artOf = (q) => {
    const r = Math.min(q.p.sx, q.p.sy) * 0.33; // the species drawing, well inside its square
    return { x0: q.p.x - r, x1: q.p.x + r, y0: q.p.y - r, y1: q.p.y + r, uid: q.p.uid };
  };
  const arts = labels.map(artOf);
  const rank = (l) => (l.p.uid === selected ? 0 : l.flag ? 1 : 2);
  const ordered = [...labels].sort((a, b) => rank(a) - rank(b) || b.p.sx * b.p.sy - a.p.sx * a.p.sy || a.p.x - b.p.x);
  for (const l of ordered) {
    const { p, label, flag } = l;
    const text = `${esc(label)}${p.count > 1 ? ` ×${p.count}` : ""}`;
    const lw = (label.length * 5.9 + 10 + (p.count > 1 ? 14 : 0)) * px;
    const others = arts.filter((a) => a.uid !== p.uid);
    if (l.inside && Math.min(p.sx, p.sy) * scale >= 84) {
      const iy = p.y + Math.min(p.sy / 2 - 5 * px, p.sy * 0.42);
      const box = lblBox(p.x, iy, lw);
      if (firstFree([box], taken, 2 * px) === 0) {
        taken.push(box);
        s += `<text class="pl-lbl" x="${p.x}" y="${iy}" stroke-width="${3 * px}" text-anchor="middle">${text}</text>`;
        continue;
      }
    }
    // keep the text inside the bed: the metre rulers sit in the pad gutters
    const cx0 = clamp(p.x, lw / 2 + 2 * px, W - lw / 2 - 2 * px);
    // rows above (flagged plants skip the first: the badge sits there),
    // then below; rows near the top edge must not rise into the ruler band
    const cands = [];
    const under0 = rowYBelow(p, 0);
    if (under0 <= L - 2 * px && !hitBadge(cx0, under0, lw)) cands.push({ row: 0, below: true, ly: under0 });
    for (let row = 0; row < 4; row++) {
      if (!(flag && row === 0) && rowY(p, row) >= 5 * px && !hitBadge(cx0, rowY(p, row), lw)) {
        cands.push({ row, below: false, ly: Math.max(rowY(p, row), 5 * px) });
      }
      if (row && rowYBelow(p, row) <= L - 2 * px && !hitBadge(cx0, rowYBelow(p, row), lw)) cands.push({ row, below: true, ly: rowYBelow(p, row) });
    }
    const boxes = cands.map((c) => lblBox(cx0, c.ly, lw));
    let i = firstFree(boxes, [...taken, ...others], 2 * px); // clear of names and drawings
    if (i < 0) i = firstFree(boxes, taken, 2 * px); // clear of names at least
    if (i < 0) {
      continue; // crowded: leave it out rather than print it over another name
    }
    const { row, below, ly } = cands[i];
    taken.push(boxes[i]);
    s += `<text class="pl-lbl" x="${cx0}" y="${ly}" stroke-width="${3 * px}" text-anchor="middle">${text}</text>`;
    if (row > 0 || Math.abs(cx0 - p.x) > 2 * px) {
      s += below
        ? `<line class="lbl-leader" x1="${cx0}" y1="${ly - 9 * px}" x2="${p.x}" y2="${p.y + p.sy / 2 + px}" stroke-width="${0.7 * px}"/>`
        : `<line class="lbl-leader" x1="${cx0}" y1="${ly + 3 * px}" x2="${p.x}" y2="${p.y - p.sy / 2 - px}" stroke-width="${0.7 * px}"/>`;
    }
  }
  s += `</g>`;
  if (prefs.showShadows && sunClock == null) s += `<g class="sun-tags">${sunHourTags(px)}</g>`;
  if (sunClock != null) s += sunPathSVG(px, B, scale);
  s += shadeGripSVG(px) + zoneGripSVG(px);
  return s + `</svg>`;
}

/* ---------- roots cross-section (Ver raíces, S5) ---------- */
/* Layout is computed in pixels (the viewBox is 1 unit = 1 px): the x axis
   keeps the space's real width while the depth axis is stretched to fill
   the space between the header and the stats card; the cm axis stays
   truthful and the note below names the soil layers in plain words. */
async function drawRoots() {
  if (!rootsData) {
    // skeleton shimmer while the cross-section loads (S5 touch)
    $("#stage").innerHTML = `<div class="roots-skel" aria-hidden="true"><i class="skel"></i><i class="skel"></i><i class="skel"></i></div>`;
    try { rootsData = await api(`/raices/`); }
    catch (e) { toast(e.message); viewMode = "top"; drawSpace(); return; }
  }
  const items = rootsData.items;
  const stage = $("#stage");
  const sorted = [...items].sort((a, b) => a.x - b.x);
  // a phone is too narrow for every root at once: it shows one plant, with
  // its neighbours faded behind, and steps through them from left to right
  if (selected != null && selected !== rootsSel) rootsUid = selected;
  rootsSel = selected;
  const one = window.innerWidth < 900 ? sorted.find((i) => i.uid === rootsUid) || sorted[0] : null;
  if (one) rootsUid = one.uid;
  const svgW = Math.max(240, stage.clientWidth || 300);

  // fill the viewport between the header and the stats card, min ~360px
  const top = stage.getBoundingClientRect().top;
  const navH = window.innerWidth < 900 ? ($(".nav")?.offsetHeight || 80) + 14 : 0;
  const targetH = clamp(window.innerHeight - top - 108 - navH - 26 - (one ? 64 : 0), one ? 320 : 360, 700);

  const axisL = 40;                      // left gutter: the cm scale
  const padR = 12;                       // right margin
  const plotW = svgW - axisL - padR;
  // the stretch of ground on screen: all of it, or the room around one plant
  const seen = one ? Math.min(space.w, one.pot ? 150 : Math.max(120, one.root_spread_cm * 1.7)) : space.w;
  const x0cm = one ? clamp(one.x - seen / 2, 0, space.w - seen) : 0;
  const sx = plotW / seen;               // px per cm along the real width
  const xOf = (x) => axisL + (x - x0cm) * sx;
  const maxDepth = Math.max(60, ...(one ? [one] : items).map((i) => (i.pot ? 0 : i.root_depth_cm))) * 1.25;

  // ---- above ground: each plant stands on the soil line at its real x.
  // No names up here (founder: a row of names over the chart read as
  // detached); each name rides its own root tip below ground instead ----
  const artH = one ? 84 : clamp(Math.round(svgW / 16), 34, 52);
  const [aw, ah] = [120, 150];
  const artW = artH * aw / ah;
  const cols = new Map(); // uid -> {x, potW, potH, colH}
  for (const it of sorted) {
    const c = { x: xOf(it.x), potW: 0, potH: 0 };
    if (it.pot) {
      c.potW = clamp(it.pot * sx, 34, 58);
      c.potH = c.potW * 1.05;
    }
    c.colH = (it.pot ? c.potH : 0) + artH;
    cols.set(it.uid, c);
  }
  const tallest = Math.max(artH, ...[...cols.values()].map((c) => c.colH));
  const gy = 12 + tallest; // ground line
  const soilH = targetH - gy - 22;       // 22px bottom ruler strip
  const sy = soilH / maxDepth;           // px per cm, vertical (stretched)
  const svgH = Math.round(gy + soilH + 22);
  const yOf = (d) => gy + d * sy;

  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgW} ${svgH}" width="${svgW}" height="${svgH}" role="group" aria-label="Corte del suelo de ${esc(space.name)}, ${items.length} plantas">`;
  s += `<defs>
    <linearGradient id="r-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--leaf)" stop-opacity="0"/><stop offset="1" stop-color="var(--leaf)" stop-opacity=".10"/></linearGradient>
    <pattern id="r-dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="2" cy="2.5" r=".9" fill="var(--ink)" opacity=".09"/><circle cx="6.5" cy="7" r=".8" fill="var(--ink)" opacity=".07"/></pattern>
    <pattern id="r-dash" width="13" height="11" patternUnits="userSpaceOnUse"><line x1="1" y1="3" x2="5" y2="3" stroke="var(--ink)" stroke-width=".8" opacity=".07"/><line x1="8" y1="8" x2="12" y2="8" stroke="var(--ink)" stroke-width=".8" opacity=".06"/></pattern>
    <pattern id="r-caliche" width="11" height="10" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.2" fill="var(--ink)" opacity=".15"/><circle cx="8" cy="7.5" r=".9" fill="var(--ink)" opacity=".12"/></pattern>
    <clipPath id="r-plot"><rect x="${axisL}" y="0" width="${plotW}" height="${svgH - 20}"/></clipPath>
  </defs>`;
  // sky above the soil line, so "above ground / below ground" reads at once
  s += `<rect class="sky" x="${axisL}" y="0" width="${plotW}" height="${gy}" rx="10" fill="url(#r-sky)"/>`;

  // soil bands at real depths: topsoil / subsoil / caliche / deep base —
  // colors only; the note below the chart names them in plain words
  const bands = [
    [0, 30, "var(--bed)", "r-dots"],
    [30, 60, "color-mix(in srgb, var(--bed) 80%, var(--ink) 6%)", "r-dash"],
    [60, 80, "color-mix(in srgb, var(--bed) 52%, var(--paper))", "r-caliche"],
    [80, maxDepth, "color-mix(in srgb, var(--bed) 62%, var(--ink) 10%)", "r-dash"],
  ];
  for (const [a, b, fill, tex] of bands) {
    if (a >= maxDepth) break;
    const y0 = yOf(a), y1 = yOf(Math.min(b, maxDepth));
    s += `<g class="soil-band" style="animation-delay:${a * 3}ms"><rect x="${axisL}" y="${y0}" width="${plotW}" height="${y1 - y0}" fill="${fill}"/><rect x="${axisL}" y="${y0}" width="${plotW}" height="${y1 - y0}" fill="url(#${tex})"/><line x1="${axisL}" y1="${y0}" x2="${axisL + plotW}" y2="${y0}" stroke="var(--bed-edge)" stroke-width="1" opacity=".6"/></g>`;
  }
  if (space.depth && space.depth < maxDepth) {
    s += `<rect x="${axisL}" y="${yOf(space.depth)}" width="${plotW}" height="3" fill="var(--ink)" opacity=".22"/>`;
  }
  // depth scale down the side: round cm ticks, faint gridlines, the unit on top
  const dStep = depthStep(sy, 22);
  for (let d = 0; d <= maxDepth; d += dStep) {
    const y = yOf(d);
    s += `<line x1="${axisL - 5}" y1="${y}" x2="${axisL}" y2="${y}" stroke="var(--ink-3)" stroke-width="1"/>`;
    if (d > 0) s += `<line x1="${axisL}" y1="${y}" x2="${axisL + plotW}" y2="${y}" stroke="var(--ink-3)" stroke-width="1" stroke-dasharray="2 5" opacity=".28"/>`;
    s += `<text class="depth-tick" x="${axisL - 8}" y="${y + 3.5}" text-anchor="end" font-size="10">${d}</text>`;
  }
  s += `<text class="depth-unit" x="${axisL - 8}" y="${gy - 8}" text-anchor="end" font-size="10">cm</text>`;
  s += `<line x1="${axisL}" y1="${gy}" x2="${axisL}" y2="${yOf(maxDepth)}" stroke="var(--ink-3)" stroke-width="1" opacity=".5"/>`;
  // width ruler along the bottom edge (round metre steps, never crowded)
  s += `<line x1="${axisL}" y1="${svgH - 15}" x2="${axisL + plotW}" y2="${svgH - 15}" stroke="var(--ink-3)" stroke-width="1" opacity=".4"/>`;
  const wStep = rulerStep(sx, 34);
  for (let x0 = Math.ceil(x0cm / wStep) * wStep; x0 <= x0cm + seen; x0 += wStep) {
    const x = xOf(x0);
    s += `<line x1="${x}" y1="${svgH - 17}" x2="${x}" y2="${svgH - 13}" stroke="var(--ink-3)" stroke-width="1"/>`;
    s += `<text class="depth-tick" x="${x}" y="${svgH - 3}" text-anchor="${x - axisL < 8 ? "start" : axisL + plotW - x < 8 ? "end" : "middle"}" font-size="9">${x0 / 100}${x0 === 0 ? "" : " m"}</text>`;
  }
  s += `<g clip-path="url(#r-plot)">`;
  // competition zones: neighbour root spreads that touch, tinted warm
  const rivals = new Set(); // who shares the ground of the plant on a phone
  for (let i = 0; i < sorted.length; i++) {
    for (let j = i + 1; j < sorted.length; j++) {
      const A = sorted[i], B = sorted[j];
      if (A.pot || B.pot || (one && A !== one && B !== one)) continue;
      const l = Math.max(A.x - A.root_spread_cm / 2, B.x - B.root_spread_cm / 2);
      const r = Math.min(A.x + A.root_spread_cm / 2, B.x + B.root_spread_cm / 2);
      if (r - l <= 1) continue;
      if (one) { rivals.add((A === one ? B : A).name); continue; }
      const d = Math.min(A.root_depth_cm, B.root_depth_cm);
      s += `<rect class="overlap" x="${xOf(l)}" y="${gy + 2}" width="${(r - l) * sx}" height="${d * sy}" rx="6"><title>Raíces de ${esc(A.name)} y ${esc(B.name)} que compiten por agua</title></rect>`;
    }
  }
  // roots + pots + plants standing on the soil line
  const selPid = selected != null ? plantByUid(selected)?.pid : null;
  const tips = [];
  (one ? [...sorted.filter((i) => i !== one), one] : sorted).forEach((it, idx) => {
    const c = cols.get(it.uid);
    const baseY = it.pot ? gy - c.potH + 3 : gy;
    const sel = one ? it === one : it.pid === selPid;
    s += `<g class="rt${sel ? " on" : ""}${one && it !== one ? " dim" : ""}" data-uid="${it.uid}" tabindex="0" role="button" aria-label="Raíces de ${esc(it.name)}: ${it.root_depth_cm} cm de profundidad${it.pot ? ", en maceta" : ""}">`;
    // invisible hit column so thin root strokes stay easy to tap (44px min)
    const hitW = Math.max(it.pot ? c.potW : it.root_spread_cm * sx, 44);
    s += `<rect x="${c.x - hitW / 2}" y="${baseY - artH}" width="${hitW}" height="${artH + (it.pot ? c.potH : it.root_depth_cm * sy)}" fill="transparent"/>`;
    if (sel && !one) {
      const hw = it.pot ? c.potW : it.root_spread_cm * sx;
      s += `<rect class="rt-hl" x="${c.x - hw / 2 - 5}" y="${baseY}" width="${hw + 10}" height="${it.pot ? c.potH - 3 : it.root_depth_cm * sy}" rx="8" fill="${it.color}" opacity=".14"/>`;
    }
    // progressive top→bottom reveal: the clip rect starts squashed at the
    // soil line (or the pot's rim) and grows to cover the whole root zone
    const clipW = (it.pot ? c.potW : it.root_spread_cm * sx) + 12;
    const clipTop = it.pot ? baseY - 2 : gy - 2;
    const clipH = it.pot ? gy - baseY + 4 : it.root_depth_cm * sy + 6;
    s += `<clipPath id="rc${it.uid}"><rect class="rt-clip" x="${c.x - clipW / 2}" y="${clipTop}" width="${clipW}" height="${clipH}" style="animation-delay:${idx * 70}ms"/></clipPath>`;
    if (it.pot) { // terracotta pot sitting on the soil line, its roots inside
      const r0 = c.potW / 2, r1 = r0 * 0.8;
      s += `<path d="M${c.x - r0} ${gy - c.potH} L${c.x - r1} ${gy} L${c.x + r1} ${gy} L${c.x + r0} ${gy - c.potH} Z" fill="var(--pot)" fill-opacity=".85" stroke="var(--pot)" stroke-width="1"/>`;
      s += `<rect x="${c.x - r0 - 1.5}" y="${gy - c.potH - 3}" width="${c.potW + 3}" height="5" rx="2" fill="var(--pot)"/>`;
      s += `<rect x="${c.x - r1 + 2}" y="${gy - 6}" width="${r1 * 2 - 4}" height="5" rx="2" fill="var(--pot-soil)"/>`;
      s += `<g clip-path="url(#rc${it.uid})">${rootStrokes("fasciculada", c.x, gy - c.potH + 6, c.potH * 0.72, c.potW * 0.32, "rgba(255,240,225,.85)", it.uid)}</g>`;
      tips.push({ it, x: c.x, y: gy + 4, sel, pot: true });
    } else {
      s += `<g clip-path="url(#rc${it.uid})">${rootStrokes(it.root_kind, c.x, gy, it.root_depth_cm * sy, (it.root_spread_cm * sx) / 2, it.color, it.uid)}</g>`;
      tips.push({ it, x: c.x, y: yOf(it.root_depth_cm), sel, pot: false });
    }
    // the plant itself, standing on the ground (or in its pot)
    const mk = CATALOG[it.pid]?.marker || "";
    s += `<svg class="rt-art" x="${c.x - artW / 2}" y="${baseY - artH}" width="${artW}" height="${artH}" viewBox="0 0 ${aw} ${ah}">${mk}</svg>`;
    s += `</g>`;
  });
  s += `</g>`;
  // the soil line drawn over the pots' bases
  s += `<line class="ground" x1="${axisL}" y1="${gy}" x2="${axisL + plotW}" y2="${gy}" stroke="var(--soil)" stroke-width="2.5" stroke-linecap="round"/>`;
  // name + depth tags on the root tips ("Lavanda · 60 cm"). Neighbours of
  // the same species at the same depth share one tag ("Lavanda ×2"); a
  // crowded tag slides to the nearest free slot with a leader line.
  const tags = [];
  for (const t of one ? tips.slice(-1) : tips) {
    const near = tags.find((g) => g.it.pid === t.it.pid && g.pot === t.pot && Math.abs(g.tips.at(-1).x - t.x) < 70);
    if (near) near.tips.push(t); else tags.push({ it: t.it, pot: t.pot, sel: t.sel, tips: [t] });
  }
  const placed = [];
  const bounds = { x0: axisL + 2, x1: axisL + plotW - 2, y0: gy + 6, y1: svgH - 24 };
  const TAG_H = 18;
  let leads = "", pills = ""; // all leaders and dots first, every pill on top
  for (const g of tags.sort((a, b) => (b.sel ? 1 : 0) - (a.sel ? 1 : 0))) {
    const t0 = g.tips[0];
    const n = g.tips.length;
    const label = `${g.it.name}${n > 1 ? ` ×${n}` : ""} · ${g.pot ? "en maceta" : `${g.it.root_depth_cm} cm`}`;
    const w = label.length * 5.9 + 24;
    const tx = n > 1 ? (t0.x + g.tips.at(-1).x) / 2 : t0.x;
    const box = placeTag(tx, t0.y, w, TAG_H, placed, bounds);
    const cy = box.y + TAG_H / 2;
    for (const t of g.tips) {
      if (!g.pot) leads += `<circle class="rt-tipdot" cx="${t.x}" cy="${t.y}" r="2.8" fill="${g.it.color}"/>`;
      const ex = box.right ? box.x : box.x + w;
      if (box.dy !== 0 || n > 1 || Math.abs(ex - t.x) > 12) leads += `<line class="rt-stem" x1="${t.x}" y1="${t.y}" x2="${ex}" y2="${cy}"/>`;
    }
    pills += `<g class="rt-tag${g.sel ? " on" : ""}"><rect x="${box.x}" y="${box.y}" width="${w}" height="${TAG_H}" rx="9"/><circle cx="${box.x + 10}" cy="${cy}" r="4" fill="${g.it.color}"/><text x="${box.x + 18}" y="${cy + 3.6}" font-size="10.5">${esc(g.it.name)}${n > 1 ? ` <tspan class="rt-n">×${n}</tspan>` : ""} · ${g.pot ? "en maceta" : `${g.it.root_depth_cm} cm`}</text></g>`;
  }
  s += leads + pills;
  s += `</svg>`;

  const at = sorted.indexOf(one);
  const pager = !one ? "" : `<div class="roots-pager">
      <button class="icon-btn" data-act="rt-step" data-v="-1" aria-label="Planta anterior"${at ? "" : " disabled"}>${icon("chev")}</button>
      <p aria-live="polite"><b>${esc(one.name)}</b><span>${at + 1} de ${sorted.length}${rivals.size ? ` · Compite por agua con ${esc(listWords([...rivals]))}` : ""}</span></p>
      <button class="icon-btn" data-act="rt-step" data-v="1" aria-label="Planta siguiente"${at < sorted.length - 1 ? "" : " disabled"}>${icon("chev")}</button>
    </div>`;
  stage.innerHTML = `<div class="roots reveal">${pager}${s}
    ${one ? "" : `<div class="roots-legend">
      <span><i class="lg-hatch"></i>Raíces que compiten por agua</span>
      <span>${potGlyph()}En maceta, sobre la tierra</span>
    </div>`}
    <p class="roots-note">Corte a escala aproximada, según el catálogo. De arriba a abajo: tierra vegetal, subsuelo, caliche (la capa dura típica de Mendoza) y suelo profundo.${space.depth ? " La línea oscura marca el fondo del cantero." : ""}</p>
    ${deskMQ.matches ? "" : rootsListHTML()}</div>`;
  if (deskMQ.matches) drawInfo(); // desktop: the list lives in the side panel
  if (reduceMotion()) $(".roots", stage).classList.remove("reveal");
  stage.querySelectorAll(".rt").forEach((g) => {
    // openPlant redraws the stage synchronously, so the droplet must be
    // emitted on the fresh .rt node or it dies with the old DOM.
    g.addEventListener("click", () => {
      const uid = g.dataset.uid;
      if (one && +uid !== one.uid) { showRoots(+uid); return; }
      openPlant(+uid); // p.uid is a number; dataset.uid is a string
      const ng = stage.querySelector(`.rt[data-uid="${uid}"]`);
      if (ng) waterDrop(ng);
    });
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPlant(+g.dataset.uid); } });
  });
}

/* Phones: turn the cross-section to another plant. */
function showRoots(uid) {
  rootsUid = uid; selected = null;
  return Promise.resolve(drawSpace());
}

/* Tapping a root column sends a droplet down the root zone — the water
   you just gave it finding the roots. WAAPI-driven, no keyframes needed. */
function waterDrop(g) {
  if (reduceMotion()) return;
  const svg = g.ownerSVGElement;
  const hit = g.querySelector("rect"); // the invisible hit column
  if (!svg || !hit || !g.animate) return;
  const cx = +hit.getAttribute("x") + +hit.getAttribute("width") / 2;
  const art = +(g.querySelector(".rt-art")?.getAttribute("height") || 34);
  const y0 = +hit.getAttribute("y") + art;   // column top + the plant art
  const len = Math.max(24, +hit.getAttribute("height") - art);
  const d = document.createElementNS(SVGNS, "circle");
  d.setAttribute("class", "water-drop");
  d.setAttribute("cx", cx); d.setAttribute("cy", y0); d.setAttribute("r", 3.2);
  svg.appendChild(d);
  d.animate(
    [{ transform: "translateY(0)", opacity: 0.95, offset: 0 },
     { transform: `translateY(${len}px)`, opacity: 0.95, offset: 0.82 },
     { transform: `translateY(${len}px)`, opacity: 0, offset: 1 }],
    { duration: clamp(len * 6, 400, 720), easing: "cubic-bezier(.5,.05,.9,.5)" },
  ).onfinish = () => d.remove();
}

/* ---------- layout ---------- */
/* Desktop two-pane mode (S3): mouse + room for the docked side panel. */
const deskMQ = matchMedia("(width >= 900px) and (hover: hover)");
const DESK_MIN_SCALE = 0.95; // px per cm: a 30 cm plant is still a 28 px square
function stageScale(stage) {
  const aw = stage.clientWidth || 300;
  // long plans take most of the screen height (S2), so a 20 x 50 m patio
  // is a readable strip, not a sliver; short plans stay width-bound. On
  // desktop the whole plan fits the window while its plants stay readable;
  // past that the page scrolls (the wheel scrolls over an svg; a finger on a
  // phone can't, so phones keep it inside the screen)
  let ah = deskMQ.matches ? clamp(window.innerHeight * 1.5, 480, 1400) : clamp(window.innerHeight * 0.62, 240, 900);
  // the sun path is watched, not scrolled: on desktop the whole sweep fits the window
  if (sunClock != null && deskMQ.matches) ah = clamp(window.innerHeight - 150, 420, 1400);
  const B = planBounds(), ring = sunClock != null ? 2 * SUN_RING : 0;
  const fit = (h) => Math.min((aw - 30 - ring) / (B.x1 - B.x0), (h - 26 - ring) / (B.y1 - B.y0));
  if (sunClock == null && deskMQ.matches) return Math.min(fit(ah), Math.max(fit(window.innerHeight - 185), DESK_MIN_SCALE));
  return fit(ah);
}

/* A finger is on a plant: a redraw now (the answer to the previous drop,
   a late drawing) would replace the plan under it and drop the plant. It
   waits for the release, which always redraws. */
let holding = false;
function drawSpace(o = {}) {
  if (holding) return Promise.resolve();
  const stage = $("#stage");
  // Re-rendering the stage drops a focused plant — restore it afterwards so
  // keyboard users can keep moving it (arrows) after each redraw.
  const focusUid = document.activeElement?.closest?.(".pl, .rt")?.dataset.uid;
  const focusSid = document.activeElement?.closest?.(".shd")?.dataset.sid;
  let render;
  if (viewMode === "roots") { render = drawRoots(); }
  else {
    const scale = stageScale(stage);
    stage.innerHTML = sandboxSVG(scale);
    if (settleUid != null && performance.now() - settleAt >= SETTLE_MS) settleUid = null;
    resolvedUids.clear(); // the resolve cue plays once on this render
    bindSandbox(stage.querySelector("svg"));
    if (sunClock != null) paintSun(sunClock); // sun mode keeps its hour across redraws
  }
  if (focusUid) stage.querySelector(`.pl[data-uid="${focusUid}"], .rt[data-uid="${focusUid}"]`)?.focus();
  if (focusSid) stage.querySelector(`.shd[data-sid="${focusSid}"]`)?.focus();
  drawInfo();
  const rb = $("#roots-btn");
  if (rb) {
    rb.setAttribute("aria-pressed", viewMode === "roots");
    const lbl = rb.querySelector("span");
    if (lbl) lbl.textContent = viewMode === "roots" ? "Ver plano" : "Ver raíces";
  }
  updateUndoBtn();
  return render || Promise.resolve();
}

/* top <-> roots as a camera tilt: the current view tips away around the
   soil line (bottom edge, perspective rotateX) and the new view swings up
   from the fold. Where 3D transforms or WAAPI are unavailable it degrades
   to a clean opacity cross-fade; reduced motion swaps instantly. */
const VIEW_TILT_MS = 240;
async function switchView(mode) {
  const stage = $("#stage");
  const old = viewMode;
  if (mode === "roots") quitSunMode(); // the sun path belongs to the plan view
  if (old === mode) { drawSpace(); return; }
  viewMode = mode;
  if (reduceMotion() || !stage.animate) { drawSpace(); return; }
  const tilt = CSS.supports && CSS.supports("transform-style", "preserve-3d");
  const origin = "50% 100%", p = "perspective(1000px) rotateX";
  const outKf = tilt
    ? [{ transform: `${p}(0deg)`, transformOrigin: origin, opacity: 1 },
       { transform: `${p}(-68deg)`, transformOrigin: origin, opacity: 0 }]
    : [{ opacity: 1 }, { opacity: 0 }];
  const inKf = tilt
    ? [{ transform: `${p}(36deg)`, transformOrigin: origin, opacity: 0 },
       { transform: `${p}(0deg)`, transformOrigin: origin, opacity: 1 }]
    : [{ opacity: 0 }, { opacity: 1 }];
  const out = stage.animate(outKf, { duration: tilt ? VIEW_TILT_MS : 140, easing: "ease-in", fill: "forwards" });
  if (mode === "roots") {
    const render = drawSpace(); // the roots fetch overlaps the tip-away
    try { await out.finished; } catch (e) { /* cancelled */ }
    if (!rootsData) out.cancel(); // still loading: show the skeleton meanwhile
    await render;
  } else {
    try { await out.finished; } catch (e) { /* cancelled */ }
    drawSpace();
  }
  out.cancel();
  try { await stage.animate(inKf, { duration: tilt ? 280 : 180, easing: "ease-out" }).finished; } catch (e) { /* cancelled */ }
}

/* "Raíces en este corte": one row per species ("Lavanda ×2"); a tap
   highlights every plant of that species in the chart. Under the chart on
   phones, in the side panel on desktop. */
function rootsListHTML() {
  if (!rootsData) return "";
  const shown = selected ?? (window.innerWidth < 900 ? rootsUid : null);
  const selPid = shown != null ? plantByUid(shown)?.pid : null;
  const rows = groupRoots([...rootsData.items].sort((a, b) => a.name.localeCompare(b.name, "es"))).map((g) => `<button class="rt-row" data-act="rt-pick" data-uid="${g.uids[0]}" aria-pressed="${g.pid === selPid}">
      <span class="swatch" style="--c:${g.color}"></span>
      <span class="grow"><b>${esc(g.name)}${g.count > 1 ? ` <span class="faint mono">×${g.count}</span>` : ""}</b><span>↓${g.root_depth_cm} cm · ↔${g.root_spread_cm} cm${g.pots ? ` · ${g.pots === g.count ? "en maceta" : `${g.pots} en maceta`}` : ""}</span></span>
    </button>`).join("")
    || `<p class="roots-note">Todavía no hay plantas en este espacio.</p>`;
  return `<section class="roots-list${deskMQ.matches ? " glass" : ""}"><h2>Raíces en este corte</h2>${rows}</section>`;
}

/* counters roll to their new value instead of jumping (S5 touch) */
let shownStats = null;
function rollNumber(el, from, to, suffix = "") {
  if (!el) return;
  if (from == null || from === to || reduceMotion()) { el.textContent = `${to}${suffix}`; return; }
  const t0 = performance.now(), D = 480;
  el.textContent = `${from}${suffix}`;
  const step = (now) => {
    const k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3);
    el.textContent = `${Math.round(from + (to - from) * e)}${suffix}`;
    if (k < 1 && el.isConnected) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
function drawInfo() {
  const info = $("#space-info");
  const n = stats.problem_count;
  const prev = shownStats;
  shownStats = { pct: stats.free_soil_pct, n };
  info.innerHTML = `${viewMode === "top" ? sunPlayerHTML() + sunMapHTML() : ""}<div class="stats glass">
    <div class="stat"><span class="label">Suelo libre</span><span class="value num" id="st-pct">${stats.free_soil_pct}%</span><span class="sub num">${fmt1(stats.free_soil_m2)} m²</span></div>
    <button class="stat" data-act="issues"><span class="label">${icon("alert", "sm")} Para revisar</span><span class="value num" id="st-n" style="color:${n ? "var(--warn)" : "var(--good)"}">${n}</span><span class="sub">${n ? "Tocá para verlas" : "Todo en orden"}</span></button>
  </div>
  <p class="how-to glass desk-only">${icon("info", "sm")}<span>Arrastrá una planta para moverla, o hacé clic en ella y después en un lugar libre del plano.</span></p>`;
  if (viewMode === "roots" && deskMQ.matches) info.insertAdjacentHTML("beforeend", rootsListHTML());
  if (prev) {
    rollNumber($("#st-pct"), prev.pct, stats.free_soil_pct, "%");
    rollNumber($("#st-n"), prev.n, n);
  }
}

/* ---------- drag / keyboard ---------- */
const SVGNS = "http://www.w3.org/2000/svg";
function plotRect(cls, sx, sy) {
  const el = document.createElementNS(SVGNS, "rect");
  el.setAttribute("class", cls);
  el.setAttribute("x", -sx / 2); el.setAttribute("y", -sy / 2);
  el.setAttribute("width", sx); el.setAttribute("height", sy);
  el.setAttribute("rx", Math.min(sx, sy) * 0.14);
  return el;
}
function bindSandbox(svg) {
  let drag = null;
  const toCm = (e) => { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; return pt.matrixTransform(svg.getScreenCTM().inverse()); };
  svg.addEventListener("pointerdown", (e) => {
    const g = e.target.closest(".pl"); if (!g) return;
    const p = plantByUid(+g.dataset.uid); if (!p) return;
    const at = toCm(e);
    drag = { g, p, dx: at.x - p.x, dy: at.y - p.y, sx: e.clientX, sy: e.clientY, moved: false, nx: p.x, ny: p.y, vx: p.x, vy: p.y };
    g.classList.add("lift");
    holding = true;
    g.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  const band = (v, lo, hi) => {
    const S = 40, f = (o) => (1 - 1 / ((o * 0.55) / S + 1)) * S;
    return v < lo ? lo - f(lo - v) : v > hi ? hi + f(v - hi) : null;
  };
  svg.addEventListener("pointermove", (e) => {
    if (!drag) return;
    if (!drag.moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) < 4) return;
    if (!drag.moved) { drag.moved = true; svg.classList.add("dragging"); }
    const at = toCm(e);
    const { p } = drag;
    // footprint ring at real adult size tracking the finger, so the true
    // space the plant will take stays visible under the lifted marker
    if (!drag.ring || !drag.ring.isConnected) {
      const ring = plotRect("drag-ring", p.sx, p.sy);
      ring.setAttribute("stroke", cat(p).color);
      svg.insertBefore(ring, svg.querySelector(".lbl-layer"));
      drag.ring = ring;
    }
    const rx = at.x - drag.dx, ry = at.y - drag.dy;
    const loX = Math.min(p.sx / 2, space.w / 2), hiX = Math.max(space.w - p.sx / 2, space.w / 2);
    const loY = Math.min(p.sy / 2, space.l / 2), hiY = Math.max(space.l - p.sy / 2, space.l / 2);
    drag.nx = clamp(snap(rx, space.cell), loX, hiX);
    drag.ny = clamp(snap(ry, space.cell), loY, hiY);
    const bx = band(rx, loX, hiX), by = band(ry, loY, hiY);
    drag.vx = bx == null ? drag.nx : bx; drag.vy = by == null ? drag.ny : by;
    drag.g.setAttribute("transform", `translate(${drag.vx} ${drag.vy})`);
    drag.ring.setAttribute("transform", `translate(${drag.vx} ${drag.vy})`);
    // over the pool or the patio the outline says so before it lands
    drag.ring.classList.toggle("no-ground", !hasGround(p, drag.nx, drag.ny));
  });
  const commit = (d) => {
    holding = false;
    d.p = plantByUid(d.p.uid) || d.p; // an answer that landed mid-drag swapped the object
    svg.classList.remove("dragging");
    if (d.nx === d.p.x && d.ny === d.p.y) { settleUid = d.p.uid; settleAt = performance.now(); drawSpace({ keepSheet: true }); return; }
    if (offline()) { blockEdit(); return; } // drop the drag, keep the plan honest
    pushPatch(d.p);
    d.p.x = d.nx; d.p.y = d.ny;
    settleUid = d.p.uid;
    settleAt = performance.now();
    drawSpace({ keepSheet: true });
    fail(async () => {
      try {
        applyResponse(await api(`/plantas/${d.p.uid}/`, "PATCH", { x: d.nx, y: d.ny }));
      } catch (e) {
        // The signal died mid-edit: roll the plant back and drop the
        // history entry so the plan never shows a change the server lost.
        const h = history.pop();
        if (h) Object.assign(d.p, h.before);
        updateUndoBtn();
        throw e;
      }
    });
    if (selected === d.p.uid) refreshPlantIssues();
  };
  const end = () => {
    if (!drag) return;
    const d = drag; drag = null;
    d.g.classList.remove("lift");
    d.ring?.remove();
    svg.classList.remove("dragging");
    if (d.moved) {
      const fx = d.vx, fy = d.vy;
      if ((fx === d.nx && fy === d.ny) || reduceMotion()) { commit(d); return; }
      const t0 = performance.now(), D = 140; // glide home from past the edge
      const step = (now) => {
        const k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3);
        d.g.setAttribute("transform", `translate(${fx + (d.nx - fx) * e} ${fy + (d.ny - fy) * e})`);
        if (k < 1 && d.g.isConnected) requestAnimationFrame(step); else commit(d);
      };
      requestAnimationFrame(step);
    } else {
      holding = false;
      openPlant(d.p.uid);
    }
  };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  // click-to-place (S3, mouse only): with a plant selected, a click on a
  // free spot of the bed moves it there — same snap, clamp, PATCH, undo
  // and settle as a drop; a dashed ghost of its footprint previews it
  const sel = () => (deskMQ.matches && viewMode === "top" && selected != null ? plantByUid(selected) : null);
  const target = (p, at) => ({
    nx: clamp(snap(at.x, space.cell), Math.min(p.sx / 2, space.w / 2), Math.max(space.w - p.sx / 2, space.w / 2)),
    ny: clamp(snap(at.y, space.cell), Math.min(p.sy / 2, space.l / 2), Math.max(space.l - p.sy / 2, space.l / 2)),
  });
  const onBed = (at) => at.x >= 0 && at.y >= 0 && at.x <= space.w && at.y <= space.l;
  let ghost = null;
  const dropGhost = () => { ghost?.remove(); ghost = null; svg.classList.remove("placing"); };
  svg.addEventListener("pointermove", (e) => {
    const p = sel();
    if (drag || !p || e.pointerType !== "mouse" || e.target.closest(".pl")) { dropGhost(); return; }
    const at = toCm(e);
    if (!onBed(at)) { dropGhost(); return; }
    if (!ghost) {
      ghost = plotRect("place-ghost", 2 * markerRadius(p.sx, svg.getScreenCTM().a), 2 * markerRadius(p.sy, svg.getScreenCTM().a));
      ghost.setAttribute("stroke", cat(p).color);
      svg.insertBefore(ghost, svg.querySelector(".lbl-layer"));
      svg.classList.add("placing");
    }
    const { nx, ny } = target(p, at);
    ghost.setAttribute("transform", `translate(${nx} ${ny})`);
  });
  svg.addEventListener("pointerleave", dropGhost);
  // a mouse resting on a plant reads what it is without opening it
  let tip = null, tipUid = null;
  const dropTip = () => { tip?.remove(); tip = null; tipUid = null; };
  svg.addEventListener("pointermove", (e) => {
    const g = e.pointerType === "mouse" && !drag && e.target.closest(".pl");
    if (!g) { dropTip(); return; }
    if (tipUid === g.dataset.uid) return;
    dropTip();
    const p = plantByUid(+g.dataset.uid); if (!p) return;
    tipUid = g.dataset.uid;
    const n = issues.filter((i) => i.sev !== "good" && (i.a === p.uid || i.b === p.uid)).length;
    tip = document.createElement("div");
    tip.className = "pl-tip";
    tip.setAttribute("aria-hidden", "true");
    tip.innerHTML = `<b>${esc(cat(p).name)}</b>${p.count > 1 ? `<span>${p.count} plantas · </span>` : ""}<span>${p.ready ? "Lista para cosechar" : STAGE_WORDS[p.stage] || ""}</span>${n ? `<div class="warn">${n === 1 ? "1 cosa para revisar" : `${n} cosas para revisar`}</div>` : ""}`;
    const box = g.querySelector(".body, .pin").getBoundingClientRect(), host = $("#stage").getBoundingClientRect();
    tip.style.left = `${box.left + box.width / 2 - host.left}px`;
    tip.style.top = `${Math.max(box.top - host.top, 64)}px`;
    $("#stage").appendChild(tip);
  });
  svg.addEventListener("pointerleave", dropTip);
  svg.addEventListener("pointerdown", dropTip);
  svg.addEventListener("click", (e) => {
    const p = sel();
    if (!p || e.target.closest(".pl")) return;
    const at = toCm(e);
    if (!onBed(at)) return;
    dropGhost();
    commit({ p, ...target(p, at) });
  });
  svg.addEventListener("keydown", (e) => {
    const g = e.target.closest(".pl"); if (!g) return;
    const p = plantByUid(+g.dataset.uid); if (!p) return;
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPlant(p.uid); return; }
    const mv = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!mv) return;
    e.preventDefault();
    if (offline()) { blockEdit(); return; }
    pushPatch(p);
    p.x = clamp(p.x + mv[0] * space.cell, p.sx / 2, space.w - p.sx / 2);
    p.y = clamp(p.y + mv[1] * space.cell, p.sy / 2, space.l - p.sy / 2);
    drawSpace({ keepSheet: true });
    fail(async () => {
      try {
        applyResponse(await api(`/plantas/${p.uid}/`, "PATCH", { x: p.x, y: p.y }));
      } catch (e) {
        const h = history.pop();
        if (h) Object.assign(p, h.before);
        updateUndoBtn();
        throw e;
      }
    });
    const again = document.querySelector(`.pl[data-uid="${p.uid}"]`); if (again) again.focus();
  });
  // hand-drawn shade (S7): drag the patch to move it, the corner grip to
  // resize it, tap it to edit its hours. Plants sit on top and win the tap;
  // with a plant waiting to be placed (desktop), the click places the plant.
  let sdrag = null;
  svg.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".pl") || sel()) return;
    const hit = e.target.closest(".shd-grip, .shd"); if (!hit) return;
    const sh = shadeById(+hit.dataset.sid); if (!sh) return;
    const g = svg.querySelector(`.shd[data-sid="${sh.id}"]`); if (!g) return;
    const at = toCm(e);
    sdrag = { g, sh, mode: hit.classList.contains("shd-grip") ? "size" : "move", ax: at.x, ay: at.y, cx: e.clientX, cy: e.clientY, moved: false, r: null };
    g.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  svg.addEventListener("pointermove", (e) => {
    if (!sdrag) return;
    if (!sdrag.moved && Math.hypot(e.clientX - sdrag.cx, e.clientY - sdrag.cy) < 4) return;
    if (!sdrag.moved) { sdrag.moved = true; svg.classList.add("dragging"); sdrag.g.classList.add("lift"); }
    const at = toCm(e);
    const r = shadeRect(sdrag.sh, at.x - sdrag.ax, at.y - sdrag.ay, sdrag.mode, space.w, space.l, space.cell, isSolid(sdrag.sh) ? SHADE_MARGIN : 0);
    sdrag.r = r;
    const body = sdrag.g.querySelector(".shd-body");
    body.setAttribute("x", r.x); body.setAttribute("y", r.y);
    body.setAttribute("width", r.w); body.setAttribute("height", r.l);
    svg.querySelector(".shd-grip")?.setAttribute("transform", `translate(${r.x + r.w} ${r.y + r.l})`);
  });
  const shadeEnd = () => {
    if (!sdrag) return;
    const d = sdrag; sdrag = null;
    svg.classList.remove("dragging");
    d.g.classList.remove("lift");
    if (!d.moved) { openShade(d.sh.id); return; }
    const r = d.r;
    if (!r || (r.x === d.sh.x && r.y === d.sh.y && r.w === d.sh.w && r.l === d.sh.l)) { drawSpace({ keepSheet: true }); return; }
    saveShade(d.sh, d.mode === "size" ? { w: r.w, l: r.l } : { x: r.x, y: r.y });
  };
  svg.addEventListener("pointerup", shadeEnd);
  svg.addEventListener("pointercancel", shadeEnd);
  svg.addEventListener("keydown", (e) => {
    const g = e.target.closest(".shd"); if (!g) return;
    const sh = shadeById(+g.dataset.sid); if (!sh) return;
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openShade(sh.id); return; }
    const mv = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!mv) return;
    e.preventDefault();
    const r = shadeRect(sh, mv[0] * space.cell, mv[1] * space.cell, "move", space.w, space.l, space.cell, isSolid(sh) ? SHADE_MARGIN : 0);
    if (r.x !== sh.x || r.y !== sh.y) saveShade(sh, { x: r.x, y: r.y });
  });
  bindZones(svg, toCm, () => !!drag || !!sdrag || !!sel());
}

/* The ground's own gestures: drag a zone to move it, its corner grip to
   resize it, tap it to edit. Plants and shades sit above and win; the ground
   layer alone is redrawn while dragging. */
function bindZones(svg, toCm, busy) {
  let zd = null;
  const px = () => 1 / svg.getScreenCTM().a;
  svg.addEventListener("pointerdown", (e) => {
    const hit = e.target.closest(".zn-grip, .zn"); if (!hit || busy()) return;
    const z = zoneById(+hit.dataset.zid); if (!z) return;
    const at = toCm(e);
    zd = { z, from: { ...z }, mode: hit.classList.contains("zn-grip") ? "size" : "move", ax: at.x, ay: at.y, cx: e.clientX, cy: e.clientY, moved: false };
    svg.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  svg.addEventListener("pointermove", (e) => {
    if (!zd || (!zd.moved && Math.hypot(e.clientX - zd.cx, e.clientY - zd.cy) < 4)) return;
    if (!zd.moved) { zd.moved = true; svg.classList.add("dragging"); }
    const at = toCm(e);
    const r = shadeRect(zd.from, at.x - zd.ax, at.y - zd.ay, zd.mode, space.w, space.l, space.cell);
    if (["x", "y", "w", "l"].every((k) => r[k] === zd.z[k])) return;
    Object.assign(zd.z, r);
    svg.querySelector("#ground").innerHTML = groundSVG(px(), 1 / px());
    svg.querySelector("#bed-clip-d").setAttribute("d", plotPath(plotLoops()));
    svg.querySelector(".zn-grip")?.setAttribute("transform", `translate(${r.x + r.w} ${r.y + r.l})`);
  });
  const end = (e) => {
    if (!zd) return;
    const d = zd; zd = null;
    svg.classList.remove("dragging");
    const { x, y, w, l } = d.z;
    Object.assign(d.z, d.from);
    if (e.type === "pointercancel") { drawSpace({ keepSheet: true }); return; }
    if (!d.moved) { openZone(d.z.id); return; }
    saveZone(d.z, { x, y, w, l });
  };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("keydown", (e) => {
    const g = e.target.closest(".zn"); if (!g) return;
    const z = zoneById(+g.dataset.zid); if (!z) return;
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openZone(z.id); return; }
    const mv = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!mv) return;
    e.preventDefault();
    const r = shadeRect(z, mv[0] * space.cell, mv[1] * space.cell, "move", space.w, space.l, space.cell);
    if (r.x !== z.x || r.y !== z.y) saveZone(z, { x: r.x, y: r.y });
  });
}

/* One ground edit: optimistic redraw, undo entry, PATCH; a lost signal
   puts the zone back. */
function saveZone(z, patch) {
  if (Object.keys(patch).every((k) => patch[k] === z[k])) { drawSpace({ keepSheet: true }); return; }
  if (offline()) { blockEdit(); return; }
  const before = { x: z.x, y: z.y, w: z.w, l: z.l, round: z.round };
  history.push({ t: "zone-patch", id: z.id, before });
  updateUndoBtn();
  Object.assign(z, patch);
  drawSpace({ keepSheet: true });
  fail(async () => {
    try {
      applyResponse(await api(`/zonas/${z.id}/`, "PATCH", patch));
      refreshZoneSheet(z.id);
    } catch (e) {
      Object.assign(z, before);
      history.pop();
      updateUndoBtn();
      throw e;
    }
  });
}

/* One shade edit: optimistic redraw, undo entry, PATCH; a lost signal
   rolls the shade back so the plan never shows what the server lost. */
function saveShade(sh, patch) {
  if (offline()) { blockEdit(); return; }
  const before = { x: sh.x, y: sh.y, w: sh.w, l: sh.l, from: sh.from, to: sh.to, pct: sh.pct, ...(isSolid(sh) ? { h: sh.h } : {}) };
  history.push({ t: "shade-patch", id: sh.id, before });
  updateUndoBtn();
  Object.assign(sh, patch);
  drawSpace({ keepSheet: true });
  fail(async () => {
    try {
      applyResponse(await api(`/sombras/${sh.id}/`, "PATCH", patch));
      refreshShadeSheet(sh);
      if (selected != null) refreshPlantIssues();
    } catch (e) {
      Object.assign(sh, before);
      history.pop();
      updateUndoBtn();
      throw e;
    }
  });
}

/* ---------- sheet ---------- */
const sheet = $("#sheet"), sheetBody = $("#sheet-body"), scrim = $("#scrim");
let onSheetClose = null, lastFocus = null;
function openSheet(html, onClose) {
  const wasOpen = sheet.classList.contains("open");
  if (!wasOpen) lastFocus = document.activeElement;
  sheetBody.innerHTML = html;
  // Every sheet opens with an .sh-head h2 — let it name the dialog (axe
  // aria-dialog-name) instead of a generic label that lies when reused.
  const sheetTitle = sheetBody.querySelector(".sh-head h2");
  if (sheetTitle) { sheetTitle.id = "sheet-title"; sheet.setAttribute("aria-labelledby", "sheet-title"); }
  else sheet.removeAttribute("aria-labelledby");
  if (!wasOpen) { sheetBody.classList.add("enter"); clearTimeout(openSheet.t); openSheet.t = setTimeout(() => sheetBody.classList.remove("enter"), 450); }
  scrim.hidden = false; requestAnimationFrame(() => scrim.classList.add("show"));
  sheet.classList.add("open"); sheet.setAttribute("aria-hidden", "false");
  onSheetClose = onClose || null;
  sheetBody.scrollTop = 0;
  setTimeout(() => { const f = sheetBody.querySelector("[autofocus], input, button"); if (f) f.focus({ preventScroll: true }); }, 60);
}
function closeSheet(silent) {
  if (!sheet.classList.contains("open")) return;
  sheet.classList.remove("open"); sheet.setAttribute("aria-hidden", "true");
  scrim.classList.remove("show"); setTimeout(() => { if (!sheet.classList.contains("open")) scrim.hidden = true; }, 160);
  const cb = onSheetClose; onSheetClose = null;
  if (cb && !silent) cb();
  if (lastFocus && document.contains(lastFocus) && !silent) lastFocus.focus({ preventScroll: true });
}
scrim.addEventListener("click", () => closeSheet());
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheet(); });

/* The grab handle drags like a native sheet: while the finger is down the
   panel tracks it 1:1; release past the pull-down threshold closes, a
   strong pull-up snaps to .full, a pull-down from .full snaps back. */
{
  const grab = sheet.querySelector(".grab");
  let startY = 0, dy = 0, grabbing = false;
  grab.addEventListener("pointerdown", (e) => {
    if (!sheet.classList.contains("open")) return;
    grabbing = true; startY = e.clientY; dy = 0;
    grab.setPointerCapture(e.pointerId);
    sheet.classList.add("dragging");
  });
  grab.addEventListener("pointermove", (e) => {
    if (!grabbing) return;
    dy = e.clientY - startY;
    const y = dy > 0 ? dy : sheet.classList.contains("full") ? 0 : dy * 0.25;
    sheet.style.transform = `translateY(${y}px)`;
  });
  const release = () => {
    if (!grabbing) return;
    grabbing = false;
    sheet.classList.remove("dragging");
    sheet.style.transform = "";
    if (dy > Math.min(160, sheet.offsetHeight * 0.35)) { closeSheet(); }
    else if (dy < -72 && !sheet.classList.contains("full")) sheet.classList.add("full");
    else if (dy > 72 && sheet.classList.contains("full")) sheet.classList.remove("full");
  };
  grab.addEventListener("pointerup", release);
  grab.addEventListener("pointercancel", release);
}

/* Long-press a rail button (~TIP_MS) to read its name — the aria-label
   that hover users get for free. Moving off or lifting clears it, and
   contextmenu is suppressed so Android's hold menu doesn't fight the tip. */
const TIP_MS = 520;
{
  const rail = $(".tools");
  if (rail) {
    let tipT = 0, tipEl = null, downX = 0, downY = 0;
    const hideTip = () => { clearTimeout(tipT); tipEl?.remove(); tipEl = null; };
    rail.addEventListener("pointerdown", (e) => {
      const b = e.target.closest(".tool");
      hideTip();
      if (!b || b.disabled) return;
      downX = e.clientX; downY = e.clientY;
      tipT = setTimeout(() => {
        const label = b.getAttribute("aria-label") || "";
        if (!label) return;
        tipEl = document.createElement("span");
        tipEl.className = "tool-tip";
        tipEl.textContent = label;
        b.appendChild(tipEl);
      }, TIP_MS);
    });
    rail.addEventListener("pointermove", (e) => {
      if ((tipT || tipEl) && Math.hypot(e.clientX - downX, e.clientY - downY) > 10) hideTip();
    });
    for (const ev of ["pointerup", "pointercancel", "pointerleave"]) rail.addEventListener(ev, hideTip);
    rail.addEventListener("contextmenu", (e) => e.preventDefault());
  }
}

/* ---------- shared fragments ---------- */
const SUN = { full: "Sol pleno", partial: "Media sombra", shade: "Sombra" };
const RIEGO = (w) => (w >= 7 ? "seguido" : w >= 4 ? "medio" : "poco");
const fmtSize = (cm) => (cm >= 100 ? `${fmtM(cm)} m` : `${cm} cm`);
/* Beginner order, same as the public plant sheet: where it lives, how
   much room it takes, when it was sown, when it fruits, who it likes. */
const keyFactsHTML = (c, p) => {
  const f = c.facts_html || {}; // server-linked glossary HTML (safe); plain strings otherwise
  const fact = (ic, label, value, cls = "") => `<div class="fact-tile ${cls}"><span>${icon(ic, "sm")}${label}</span><b>${value}</b></div>`;
  const facts = [
    fact("sun", "Dónde", f.sun || SUN[c.sun], "f-sun"),
    fact("drop", "Riego", RIEGO(c.water).replace(/^./, (x) => x.toUpperCase()), "f-water"),
    fact("ruler", "Cuánto lugar", `${fmtSize(c.sx)} × ${fmtSize(c.sy)}`, "f-room"),
  ];
  if (p && p.planted) facts.push(fact("sprout", "Cuándo sembrar", fmtD(p.planted)));
  if (c.days) facts.push(fact("basket", "Cuándo cosechar", `a los ${c.days[0]}–${c.days[1]} días`));
  if (p) {
    const good = [], bad = [];
    for (const i of issues) {
      if (i.kind !== "good_neighbors" && i.kind !== "bad_neighbors") continue;
      if (i.a !== p.uid && i.b !== p.uid) continue;
      const other = plantByUid(i.a === p.uid ? i.b : i.a);
      if (other) (i.kind === "good_neighbors" ? good : bad).push(CATALOG[other.pid].name);
    }
    if (good.length || bad.length) {
      const t = [good.length ? `bien con ${good.slice(0, 3).join(", ")}` : "", bad.length ? `mal con ${bad.slice(0, 3).join(", ")}` : ""].filter(Boolean).join("; ");
      facts.push(fact("leaf", "Con quién se lleva", t.replace(/^./, (x) => x.toUpperCase()), "wide"));
    }
  }
  return facts.join("");
};

function issueHTML(it, withJump) {
  const ic = it.sev === "good" ? "sprout" : "alert";
  const fixP = it.fix != null ? plantByUid(it.fix) : null;
  return `<div class="issue ${it.sev}">${icon(ic)}<div class="grow"><div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"><b>${it.type}</b><span class="pill plain">${it.conf}</span></div><span>${it.text_html || esc(it.text)}</span><div class="actions" style="gap:14px">${fixP ? `<button class="link" data-act="pot-on" data-uid="${it.fix}" style="display:inline-flex;align-items:center;gap:6px">${potGlyph()}Poner ${esc(the(fixP.pid))} en maceta</button>` : ""}${withJump ? `<button class="link" data-act="jump" data-uid="${it.a}">Ver en el plano</button>` : ""}</div></div></div>`;
}

/* ---------- harvest log ---------- */
const localToday = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const fmtD = (iso) => { const [, m, d] = iso.split("-"); return `${+d}/${+m}`; };

function harvestListHTML(list) {
  if (!list || !list.length)
    return `<p class="muted" style="padding:4px 10px">Todavía no registraste cosechas.</p>`;
  return `<div class="panel glass" style="padding:0 6px">${list.map((h) => `
    <div class="row">
      <div class="grow"><h3>${h.amount != null ? `${dec(h.amount)} ${esc(h.unit_label)}` : esc(h.unit_label)}</h3>
      <p class="mono">${fmtD(h.date)}${h.note ? ` · ${esc(h.note)}` : ""}</p></div>
      <button class="icon-btn" data-act="harvest-del" data-hid="${h.id}" aria-label="Borrar la cosecha del ${fmtD(h.date)}">${icon("trash")}</button>
    </div>`).join("")}</div>`;
}

function harvestFormHTML(uid) {
  const today = localToday();
  return `<div class="panel glass sheet-panel" id="harvest-form-box-inner">
    <div class="form">
      <div class="field"><label for="hv-date">Fecha</label><input id="hv-date" type="date" value="${today}" max="${today}"></div>
      <div class="field"><label for="hv-amount">Cantidad (opcional)</label><input id="hv-amount" inputmode="decimal" placeholder="12" autocomplete="off"></div>
      <div class="field"><label for="hv-unit">Unidad</label><select id="hv-unit">
        <option value="unidades">unidades</option><option value="g">g</option><option value="kg">kg</option><option value="atados">atados</option>
      </select></div>
      <div class="field"><label for="hv-note">Nota (opcional)</label><input id="hv-note" maxlength="200" placeholder="para salsa" autocomplete="off"></div>
    </div>
    <p class="err" id="hv-err" hidden></p>
    <div class="actions"><button class="btn primary" data-act="harvest-save" data-uid="${uid}">Guardar cosecha</button></div>
  </div>`;
}

function harvestSection(uid, sheetData) {
  if (space.kind !== "harvest") return "";
  return `<div class="section">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
      <h2>Cosechas</h2>
      <button class="chip" data-act="harvest-form" data-uid="${uid}">${icon("plus", "sm")}Registrar cosecha</button>
    </div>
    <div id="harvest-box">${harvestListHTML(sheetData ? sheetData.harvests : [])}</div>
    <div id="harvest-form-box"></div>
  </div>`;
}

/* ---------- plant sheet ---------- */
/* "¿Cómo está hoy?": the owner marks the stage they see. The app only
   estimates one from the sowing date, and asks again after a while. */
function stagesHTML(uid, p, c, d) {
  const due = d.stage_due;
  return `<div class="stages">
      <h2>¿Cómo está hoy?</h2>
      <div class="stage-row" role="group" aria-label="Etapa de la planta">
        ${d.stages.map((s) => `<button data-act="stage" data-uid="${uid}" data-v="${s.key}" aria-pressed="${s.key === d.stage}"><span aria-hidden="true">${s.art}</span>${esc(s.label)}</button>`).join("")}
      </div>
      ${due ? `<div class="issue warn stage-due">${icon("sprout")}<div class="grow"><b>Ya pasó un tiempo</b><span>Suele ser momento de pasar a ${esc(due.label)}. ¿La ves así?</span><div class="actions"><button class="btn" data-act="stage" data-uid="${uid}" data-v="${due.key}">Sí, pasar a ${esc(due.label)}</button><button class="btn" data-act="stage-wait" data-uid="${uid}">Todavía no</button></div></div></div>`
        : p.stage_own ? "" : `<p class="faint">${p.planted ? "Lo estimamos por la fecha en que la plantaste." : "Tocá la que más se parece a la tuya."}</p>`}
      ${sizeNow(p) < 1 ? `<p class="faint">La línea punteada en el plano es el lugar que va a ocupar de adulta.</p>` : ""}
    </div>`;
}
/* One closed line per extra topic. What the owner opened stays open while
   the same plant's sheet redraws (switching to a pot redraws it). */
let openTopics = { uid: null, ids: new Set() };
const topic = (id, title, body, note = "", hidden = false) => {
  const on = openTopics.ids.has(id);
  return `<div class="disc topic${on ? " open" : ""}" id="topic-${id}"${hidden ? " hidden" : ""}>
      <button class="disc-btn" data-act="disc-toggle" data-topic="${id}" aria-expanded="${on}" aria-controls="topic-${id}-body"><span class="grow">${title}</span>${note}${icon("chev", "sm")}</button>
      <div class="disc-body" id="topic-${id}-body"><div>${body}</div></div>
    </div>`;
};
const sunPill = (uid) => {
  const h = sunHours[uid];
  if (!h) return "";
  const ok = h.effective >= h.min;
  return `<span class="pill ${ok ? "good" : "warn"}">${ok ? "Le alcanza" : "Le falta sol"}</span>`;
};
async function openPlant(uid) {
  selected = uid;
  if (openTopics.uid !== uid) openTopics = { uid, ids: new Set() };
  selectedShade = null;
  drawSpace({ keepSheet: true });
  const p = plantByUid(uid); if (!p) return;
  const c = cat(p);
  let sheetData = null;
  try { sheetData = await api(`/plantas/${uid}/hoja/`); } catch (e) { /* art optional */ }
  // a cap is rarely a multiple of 5: the sizes step by 1 so they can reach it
  const sl = (key, label, min, max, step = 5) => `<div class="slider"><label for="sl-${key}">${label}</label><input type="range" id="sl-${key}" min="${min}" max="${max}" step="${step}" value="${p[key]}" data-key="${key}"><output class="mono num" id="out-${key}">${p[key]} cm</output></div>`;
  openSheet(`
    <div class="sh-head plant-head"><span class="swatch" style="--c:${c.color}"></span><div class="grow"><h2>${esc(c.name)}${p.count > 1 ? ` <span class="faint mono">×${p.count}</span>` : ""}</h2></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    ${sheetData ? stagesHTML(uid, p, c, sheetData) : ""}
    ${sheetData && sheetData.growth ? `<p class="grow-line">${icon("sprout", "sm")}${esc(sheetData.growth)}</p>` : ""}
    ${sheetData && sheetData.plant.toxicity_note ? `<div class="issue ${sheetData.plant.toxic_label ? "crit" : "warn"} tox-note">${icon("alert")}<div class="grow"><b>${esc(sheetData.plant.toxic_label || "Qué parte es tóxica")}</b><span>${esc(sheetData.plant.toxicity_note)}</span></div></div>` : ""}
    <div class="issues" id="plant-issues" aria-label="Vecinos y suelo"></div>
    <div class="section">
      <h2>Lo que necesita</h2>
      <div class="fact-tiles">${keyFactsHTML(sheetData?.plant || c, p)}</div>
    </div>
    ${harvestSection(uid, sheetData)}
    <div class="topics">
    ${topic("sun", "Sol en este lugar", `<div id="sun-here-box">${sunHereHTML(uid)}</div>`, `<span id="sun-pill">${sunPill(uid)}</span>`, !sunHours[uid])}
    ${topic("size", "Tamaño y maceta", `
      <div class="plant-in"><h3>Plantada en</h3>
        <div class="seg glass" role="group" aria-label="Plantada en" style="grid-template-columns:1fr 1fr">
          <button data-act="pot-mode" data-v="ground" data-uid="${uid}" aria-pressed="${!p.pot}">Suelo</button>
          <button data-act="pot-mode" data-v="pot" data-uid="${uid}" aria-pressed="${!!p.pot}">${potGlyph()}Maceta</button>
        </div>
      </div>
      ${p.pot ? `<div class="plant-in"><h3>Forma</h3>
        <div class="seg glass" role="group" aria-label="Forma de la maceta" style="grid-template-columns:1fr 1fr">
          <button data-act="pot-shape" data-v="round" data-uid="${uid}" aria-pressed="${potRound(p)}">${potGlyph()}Redonda</button>
          <button data-act="pot-shape" data-v="rect" data-uid="${uid}" aria-pressed="${!potRound(p)}">${potGlyph(true)}Rectangular</button>
        </div></div>
      ${sl("pot", potRound(p) ? "Maceta Ø" : "Maceta, largo", 15, 120)}${p.pot < Math.min(p.sx, p.sy) * 0.4 ? `<p style="font-size:14px;color:var(--warn)">Parece chica para una planta de ${p.sx} cm.</p>` : ""}` : ""}
        <p class="faint" style="font-size:14px">Adulta según catálogo: ${c.sx} × ${c.sy} × ${c.h} cm</p>
        ${sl("sx", "Ancho", 10, sizeCap(p, "x"), 1)}${sl("sy", "Largo", 10, sizeCap(p, "y"), 1)}${sl("h", "Alto", 10, Math.max(40, c.h * 2, p.h))}
        <p class="size-cap" id="size-cap" role="status"></p>`)}
    </div>
    <div class="actions">
      <button class="btn icon danger" data-act="remove" data-uid="${uid}" aria-label="Quitar ${esc(the(p.pid))}">${icon("trash")}</button>
      <button class="btn primary" data-act="close">Listo</button>
    </div>`, () => { selected = null; drawSpace({ keepSheet: true }); });
  refreshPlantIssues();
  bindSliders(p);
}
function refreshPlantIssues() {
  const box = $("#plant-issues"); if (!box || selected == null) return;
  const sun = $("#sun-here-box"); if (sun) sun.innerHTML = sunHereHTML(selected);
  const pill = $("#sun-pill"); if (pill) pill.innerHTML = sunPill(selected);
  const sunTopic = $("#topic-sun"); if (sunTopic) sunTopic.hidden = !sunHours[selected]; // no shades drawn, no hours
  const mine = issues.filter((i) => i.a === selected || i.b === selected);
  box.innerHTML = mine.length ? mine.map((i) => issueHTML(i, false)).join("") : `<div class="issue good">${icon("check")}<div class="grow"><b>Sin conflictos</b><span>Esta planta tiene lugar, luz y tierra compatible a su alrededor.</span></div></div>`;
}
/* Growing one way pushes the plant off whatever it touches, so it can fill
   the whole stretch; at the end the sheet says what stopped it. */
function fitInRoom(p, axis, max) {
  const s = "s" + axis, side = axis === "x" ? space.w : space.l;
  const r = sizeRoom(p, axis);
  const fits = p[s] <= r.hi - r.lo + 0.5;
  const lo = fits ? r.lo : 0, hi = fits ? r.hi : side;
  p[axis] = clamp(p[axis], Math.min(lo + p[s] / 2, (lo + hi) / 2), Math.max(hi - p[s] / 2, (lo + hi) / 2));
  const note = $("#size-cap");
  const by = [r.loBy, r.hiBy].filter(Boolean).map((q) => the(q.pid).toLowerCase());
  note.textContent = p[s] < max ? "" : `Hasta acá llega: ${by.length ? `al lado está ${[...new Set(by)].join(" y ")}` : "es el borde del espacio"}.`;
  // the other side's stretch depends on this one
  const other = axis === "x" ? "y" : "x", twin = $("#sl-s" + other);
  if (twin) twin.max = sizeCap(p, other);
}
function bindSliders(p) {
  sheetBody.querySelectorAll("input[type=range]").forEach((inp) => {
    let before = null; // as it was before this pull of the slider, for undo
    const axis = { sx: "x", sy: "y" }[inp.dataset.key];
    inp.addEventListener("input", () => {
      before = before || snapshot(p);
      const v = +inp.value; p[inp.dataset.key] = v;
      if (axis) fitInRoom(p, axis, +inp.max);
      $("#out-" + inp.dataset.key).textContent = v + " cm";
      drawSpace({ keepSheet: true });
    });
    inp.addEventListener("change", () => {
      history.push({ t: "patch", uid: p.uid, before: before || snapshot(p) });
      before = null;
      updateUndoBtn();
      fail(async () => {
        const res = await api(`/plantas/${p.uid}/`, "PATCH", { x: p.x, y: p.y, sx: p.sx, sy: p.sy, h: p.h, pot: p.pot });
        applyResponse(res); refreshPlantIssues();
      });
    });
  });
}

/* ---------- catalog ---------- */
function openCatalog() {
  const list = (q) => state.catalog
    .filter((c) => !q || (c.name + " " + c.sci).toLowerCase().includes(q.toLowerCase()))
    .map((c) => `<button class="row cat-row" data-act="place" data-pid="${c.slug}"><span class="swatch" style="--c:${c.color}"></span><div class="grow"><h2>${esc(c.name)}${c.native ? ` <span class="pill good">Nativa</span>` : ""}${c.invasive_ar ? ` <span class="pill crit">Invasora</span>` : ""}</h2><p class="mono">Ø ${c.sx === c.sy ? c.sx : `${c.sx}×${c.sy}`} cm · ${c.h} cm de alto</p></div><span class="fact" style="height:26px">${icon(c.sun === "full" ? "sun" : "leaf", "sm")}${c.sun === "full" ? "Sol" : "Sombra"}</span></button>`).join("")
    || `<p class="muted" style="padding:12px">Ninguna planta coincide. Probá con el nombre común o el científico.</p>`;
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>Agregar una planta</h2><p class="muted">En ${esc(space.name)}. Los tamaños son de planta adulta.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <label class="search">${icon("search", "sm")}<input id="cat-search" type="search" placeholder="Buscá ${space.kind === "garden" ? "ornamentales" : "cultivos"}" aria-label="Buscar plantas" autocomplete="off"></label>
    <button class="row shd-kind shd-cta glass" data-act="shade-new"><span class="shd-swatch shd-wall" aria-hidden="true"></span><span class="grow"><b>Agregar una sombra</b><span>¿Una pared, un techo, el árbol del vecino o una media sombra le tapan el sol?</span></span>${icon("chev", "sm go")}</button>
    <button class="row shd-kind shd-cta glass" data-act="ground"><span class="zn-swatch zn-pool" aria-hidden="true"></span><span class="grow"><b>Darle forma al terreno</b><span>¿Es en L? ¿Hay una pileta, un patio, un camino? Ubicalos en el plano.</span></span>${icon("chev", "sm go")}</button>
    <div class="panel" id="cat-list" style="padding:0">${list("")}</div>`);
  $("#cat-search").addEventListener("input", (e) => { $("#cat-list").innerHTML = list(e.target.value.trim()); });
}

/* A new plant from the catalog: the server finds it a free spot. */
function placeNew(slug) {
  fail(async () => {
    const res = await api(`/plantas/`, "POST", { pid: slug });
    applyResponse(res);
    const { uid } = res.placement;
    history.push({ t: "created", uid });
    updateUndoBtn();
    closeSheet(true); selected = uid; drawSpace({ keepSheet: true });
    toast(`${The(slug)} quedó en el plano`);
    openPlant(uid);
    plantIn(uid);
    window.SaphiSpark?.(document.querySelector(`.pl[data-uid="${uid}"]`));
  });
}

/* ---------- issues sheet ---------- */
function openIssues() {
  const probs = issues.filter((i) => i.sev !== "good"), goods = issues.filter((i) => i.sev === "good");
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>${probs.length ? `${probs.length} para revisar en ${esc(space.name)}` : "Todo en orden"}</h2><p class="muted">Espacio, sombra, suelo y plantas invasoras.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="issues">${probs.sort((a, b) => (a.sev === "crit" ? 0 : 1) - (b.sev === "crit" ? 0 : 1)).map((i) => issueHTML(i, true)).join("") || `<div class="issue good">${icon("check")}<div class="grow"><b>Nada para arreglar</b><span>Cada planta tiene lugar, luz y tierra compatible.</span></div></div>`}</div>
    ${goods.some((i) => i.a !== i.b) ? `<div class="section"><h2>Buenas parejas</h2><div class="issues">${goods.filter((i) => i.a !== i.b).map((i) => issueHTML(i, false)).join("")}</div></div>` : ""}
    ${goods.some((i) => i.a === i.b) ? `<div class="section"><h2>Sombra que ayuda</h2><div class="issues">${goods.filter((i) => i.a === i.b).map((i) => issueHTML(i, true)).join("")}</div></div>` : ""}
    <p class="faint" style="font-size:12px">Medido: calculado con el tamaño de las plantas. Documentado: respaldado por fuentes de horticultura. Tradicional: consejo común de jardinería, con menos evidencia. Estimado: calculado con la altura de la planta y la dirección del sol, o con datos de suelo de ejemplo.</p>`);
}

/* ---------- shade sheets (S7) ---------- */
const shadeSummary = (sh) => (isSolid(sh)
  ? `${heightName(sh) || "Altura"}: ${fmtHeight(sh.h || 0)}. Su sombra se mueve con el sol.`
  : `Frena el ${sh.pct} % del sol ${shadeHours(sh)}`);
const under = (sh) => space.plants.filter((p) => p.x >= sh.x && p.x <= sh.x + sh.w && p.y >= sh.y && p.y <= sh.y + sh.l);
/* Plants a solid thing's shadow reaches, with the hours (server truth). */
const shadedBy = (sh) => space.plants.filter((p) => (sunHours[p.uid]?.by || []).includes(sh.id));

function shadePlantsHTML(sh) {
  const solid = isSolid(sh);
  const list = solid ? shadedBy(sh) : under(sh);
  if (!list.length) return `<p class="muted shd-empty">${solid ? "Su sombra no llega a ninguna planta en esta época del año." : "Ninguna planta queda debajo por ahora."}</p>`;
  return `<div class="panel glass" style="padding:0 6px">${list.map((p) => {
    const h = sunHours[p.uid];
    const ok = h ? h.effective >= h.min : true;
    let line = h ? `Unas ${fmtH(h.effective)} h de sol · necesita ${fmtH(h.min)}` : "Calculando el sol…";
    if (solid && h) {
      const hrs = h.by.map((b, k) => (b === sh.id ? h.start + k : null)).filter((x) => x != null);
      line = `A su sombra ${hourRanges(hrs)} · le quedan unas ${fmtH(h.effective)} h de sol`;
    }
    return `<button class="row shd-plant" data-act="jump" data-uid="${p.uid}"><span class="swatch" style="--c:${cat(p).color}"></span><span class="grow"><b>${esc(cat(p).name)}</b><span>${line}</span></span><span class="pill ${ok ? "good" : "warn"}">${ok ? "Le alcanza" : "Le falta sol"}</span></button>`;
  }).join("")}</div>`;
}

function hourOptions(cur, first, last, edge) {
  const opts = [];
  if (edge === "from") opts.push(`<option value="0"${cur <= 0 ? " selected" : ""}>Al amanecer</option>`);
  for (let h = first; h <= last; h++) opts.push(`<option value="${h}"${h === cur ? " selected" : ""}>${h} h</option>`);
  if (edge === "to") opts.push(`<option value="24"${cur >= 24 ? " selected" : ""}>Al anochecer</option>`);
  return opts.join("");
}
function heightOptions(cur) {
  const opts = [];
  for (let cm = 50; cm <= 2000; cm += cm < 500 ? 50 : 100) opts.push(`<option value="${cm}"${cm === cur ? " selected" : ""}>${fmtHeight(cm)}</option>`);
  if (cur && !opts.some((o) => o.includes(`value="${cur}"`))) opts.unshift(`<option value="${cur}" selected>${fmtHeight(cur)}</option>`);
  return opts.join("");
}

function openShade(id) {
  const sh = shadeById(id); if (!sh) return;
  selectedShade = id; selected = null;
  if (viewMode !== "top") viewMode = "top";
  drawSpace({ keepSheet: true });
  const k = SHADE_KINDS[sh.kind];
  const solid = isSolid(sh);
  const heights = solid ? `<div class="section">
      <h2>¿Qué tan alt${sh.kind === "roof" ? "o" : sh.kind === "tree" ? "o" : "a"} es?</h2>
      <div class="seg glass shd-heights" role="group" aria-label="Altura" style="--n:${k.heights.length}">
        ${k.heights.map(([l, v]) => `<button data-act="shade-height" data-sid="${id}" data-v="${v}" aria-pressed="${sh.h === v}"><span>${l}</span><span class="mono">${fmtHeight(v)}</span></button>`).join("")}
      </div>
      <div class="shd-pick"><label for="shd-h">O la altura exacta</label><select id="shd-h" data-sid="${id}">${heightOptions(sh.h)}</select></div>
      <p class="hint">Con la altura y el lugar, Saphi calcula hacia dónde cae su sombra a cada hora, según tu zona y la época del año.</p>
    </div>` : "";
  const hours = solid ? "" : `<div class="section">
      <h2>¿Cuándo está puesta?</h2>
      <div class="seg glass shd-hours" role="group" aria-label="Cuándo está puesta">
        ${HOUR_PRESETS.map(([l, a, b]) => `<button data-act="shade-hours" data-sid="${id}" data-from="${a}" data-to="${b}" aria-pressed="${a === sh.from && b === sh.to}">${l}</button>`).join("")}
      </div>
      <div class="shd-pick">
        <label for="shd-from">O más exacto</label>
        <select id="shd-from" data-sid="${id}" aria-label="Desde qué hora">${hourOptions(sh.from, 5, 21, "from")}</select>
        <select id="shd-to" data-sid="${id}" aria-label="Hasta qué hora">${hourOptions(sh.to, 6, 22, "to")}</select>
      </div>
      <p class="err" id="shd-err" hidden></p>
      <p class="hint">Una malla siempre da más o menos la misma sombra: alcanza con decir en qué horas está.</p>
    </div>
    <div class="section">
      <h2>¿Cuánto sol frena?</h2>
      <div class="seg glass shd-pct" role="group" aria-label="Cuánto sol frena la media sombra">
        ${CLOTH_PCTS.map((v) => `<button data-act="shade-pct" data-sid="${id}" data-v="${v}" aria-pressed="${sh.pct === v}">${v} %</button>`).join("")}
      </div>
      <p class="hint" id="shd-pct-hint">${pctHint(sh.pct)}</p>
    </div>`;
  openSheet(`
    <div class="sh-head"><span class="shd-swatch shd-${sh.kind}" aria-hidden="true"></span><div class="grow"><h2>${k.name}</h2><p class="muted" id="shd-sum">${shadeSummary(sh)}</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    ${heights}${hours}
    ${solid ? `<button class="btn sun-cta" data-act="sun-open">${icon("play", "sm")}Ver cómo se mueve su sombra</button>` : ""}
    <div class="section"><h2>${solid ? "Plantas a su sombra" : "Plantas debajo"}</h2><div id="shade-plants">${shadePlantsHTML(sh)}</div></div>
    <p class="how-to">${icon("info", "sm")}<span>${solid
      ? "Arrastrala en el plano hasta donde está de verdad, aunque quede fuera del cantero. Tirá del punto de la esquina para darle su largo y su ancho."
      : "Arrastrala en el plano para ubicarla donde está puesta. Tirá del punto de la esquina para agrandarla o achicarla."}</span></p>
    <div class="actions">
      <button class="btn icon danger" data-act="shade-remove" data-sid="${id}" aria-label="Quitar ${k.the}">${icon("trash")}</button>
      <button class="btn primary" data-act="close">Listo</button>
    </div>`, () => { selectedShade = null; drawSpace({ keepSheet: true }); });
}
const pctHint = (pct) => `Frena el ${pct} % del sol y deja pasar el otro ${100 - pct} %. Las mallas se venden por el porcentaje que frenan: para tomates alcanza con 35 %, para lechugas 50 %.`;

/* After an edit, refresh the open shade sheet in place (keeps focus). */
function refreshShadeSheet(sh) {
  if (selectedShade !== sh.id || !$("#shade-plants")) return;
  $("#shade-plants").innerHTML = shadePlantsHTML(sh);
  $("#shd-sum").textContent = shadeSummary(sh);
  sheetBody.querySelectorAll('[data-act="shade-hours"]').forEach((b) => b.setAttribute("aria-pressed", +b.dataset.from === sh.from && +b.dataset.to === sh.to));
  sheetBody.querySelectorAll('[data-act="shade-pct"]').forEach((b) => b.setAttribute("aria-pressed", +b.dataset.v === sh.pct));
  sheetBody.querySelectorAll('[data-act="shade-height"]').forEach((b) => b.setAttribute("aria-pressed", +b.dataset.v === sh.h));
  const f = $("#shd-from"), t = $("#shd-to"), hs = $("#shd-h");
  if (f) f.value = String(sh.from <= 0 ? 0 : sh.from);
  if (t) t.value = String(sh.to >= 24 ? 24 : sh.to);
  if (hs) hs.innerHTML = heightOptions(sh.h);
  const ph = $("#shd-pct-hint"); if (ph) ph.textContent = pctHint(sh.pct);
  const err = $("#shd-err"); if (err) err.hidden = true;
}

function openShadeKinds() {
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>Agregar una sombra</h2><p class="muted">¿Qué le hace sombra a ${esc(space.name)}? Después la ubicás en el plano, aunque esté fuera del cantero.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="panel glass" style="padding:0 6px">
      ${Object.entries(SHADE_KINDS).map(([kind, k]) => `<button class="row shd-kind" data-act="shade-add" data-kind="${kind}"><span class="shd-swatch shd-${kind}" aria-hidden="true"></span><span class="grow"><b>${k.name}</b><span>${k.hint}</span></span>${icon("plus", "sm")}</button>`).join("")}
    </div>
    <p class="faint" style="font-size:12px">Saphi sigue al sol de tu zona hora por hora, suma las horas que le llegan a cada planta y te avisa si no le alcanzan.</p>`);
}

/* ---------- ground sheets: the plot's shape, pool, patio... ---------- */
const zoneSwatch = (kind) => `<span class="zn-swatch zn-${kind}" aria-hidden="true"></span>`;
function openGround() {
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>La forma de tu terreno</h2><p class="muted">${esc(space.name)} mide ${fmtM(space.w)} × ${fmtM(space.l)} m. Sumá lo que tenga y ubicalo en el plano.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    ${zones.length ? `<div class="section"><h2>En tu plano</h2><div class="panel glass" style="padding:0 6px">${zones.map((z) => `<button class="row shd-kind" data-act="zone-open" data-zid="${z.id}">${zoneSwatch(z.kind)}<span class="grow"><b>${ZONE_KINDS[z.kind].name}</b><span>${zoneSize(z)}</span></span>${icon("chev", "sm go")}</button>`).join("")}</div></div>` : ""}
    <div class="section"><h2>Agregar</h2><div class="panel glass" style="padding:0 6px">
      ${Object.entries(ZONE_KINDS).map(([kind, k]) => `<button class="row shd-kind" data-act="zone-add" data-kind="${kind}">${zoneSwatch(kind)}<span class="grow"><b>${kind === "out" ? "Recortar una esquina (forma de L)" : k.name}</b><span>${k.hint}</span></span>${icon("plus", "sm")}</button>`).join("")}
    </div></div>`);
}
/* Where a new zone starts: a corner for the cut, the back for the house,
   the front for the patio, the middle for the rest. */
function newZoneRect(kind) {
  const c = Math.max(space.cell, 10), W = space.w, L = space.l;
  const part = (v, k) => clamp(Math.round((v * k) / c) * c, c, v);
  const box = (w, l, x, y) => ({ x: clamp(Math.round(x / c) * c, 0, W - w), y: clamp(Math.round(y / c) * c, 0, L - l), w, l });
  if (kind === "out") {
    // the first corner nothing is planted in, clockwise from the top right
    const w = part(W, 0.5), l = part(L, 0.5);
    const spots = [[W - w, 0], [W - w, L - l], [0, L - l], [0, 0]].map(([x, y]) => ({ x, y, w, l }));
    const clear = (r) => !zones.some((z) => z.x < r.x + r.w && z.x + z.w > r.x && z.y < r.y + r.l && z.y + z.l > r.y) && !under(r).length;
    return spots.find(clear) || spots[0];
  }
  if (kind === "build") return box(W, part(L, 0.25), 0, 0);
  if (kind === "deck") return box(W, part(L, 0.2), 0, L);
  if (kind === "path") { const w = Math.min(part(W, 0.2), 80 > c ? Math.round(80 / c) * c : c); return box(w, L, (W - w) / 2, 0); }
  const w = part(W, 0.4), l = part(L, 0.3);
  return box(w, l, (W - w) / 2, (L - l) / 2);
}
function zonePlantsHTML(z) {
  const list = z.kind === "bed" ? [] : space.plants.filter((p) => zoneAt(zones, p.x, p.y)?.id === z.id && !hasGround(p, p.x, p.y));
  if (!list.length) return "";
  return `<h2>${list.length === 1 ? "Una planta quedó encima" : `${list.length} plantas quedaron encima`}</h2><div class="panel glass" style="padding:0 6px">${list.map((p) => `<button class="row shd-plant" data-act="jump" data-uid="${p.uid}"><span class="swatch" style="--c:${cat(p).color}"></span><span class="grow"><b>${esc(cat(p).name)}</b><span>Arrastrala hasta donde haya tierra</span></span>${icon("chev", "sm go")}</button>`).join("")}</div>`;
}
const ZONE_FIELDS = [["w", "Ancho (m)"], ["l", "Largo (m)"], ["x", "Desde la izquierda (m)"], ["y", "Desde arriba (m)"]];
function openZone(id) {
  const z = zoneById(id); if (!z) return;
  selectedZone = id; selectedShade = null; selected = null;
  viewMode = "top";
  const k = ZONE_KINDS[z.kind];
  const corners = z.kind !== "out" ? "" : `<div class="section"><h2>¿Qué esquina falta?</h2><div class="seg glass zn-corners" role="group" aria-label="Esquina que falta">${[["tl", "Arriba a la izquierda"], ["tr", "Arriba a la derecha"], ["bl", "Abajo a la izquierda"], ["br", "Abajo a la derecha"]].map(([c, l]) => `<button data-act="zone-corner" data-zid="${id}" data-v="${c}" aria-label="${l}"><i class="ell ell-${c}"></i></button>`).join("")}</div></div>`;
  const shape = !k.round ? "" : `<div class="section"><h2>Forma</h2><div class="seg glass" role="group" aria-label="Forma" style="grid-template-columns:1fr 1fr">${[[0, "Rectangular"], [1, "Ovalada"]].map(([v, l]) => `<button data-act="zone-round" data-zid="${id}" data-v="${v}" aria-pressed="${!!z.round === !!v}">${l}</button>`).join("")}</div></div>`;
  openSheet(`
    <div class="sh-head">${zoneSwatch(z.kind)}<div class="grow"><h2>${k.name}</h2><p class="muted" id="zn-sum">${zoneSize(z)}</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    ${corners}${shape}
    <div class="section"><h2>Medidas</h2><div class="form zn-form">${ZONE_FIELDS.map(([f, l]) => `<div class="field"><label for="zn-${f}">${l}</label><input id="zn-${f}" data-zf="${f}" data-zid="${id}" inputmode="decimal" value="${dec(z[f] / 100)}"></div>`).join("")}</div></div>
    <div class="section" id="zn-plants">${zonePlantsHTML(z)}</div>
    ${z.kind === "build" ? `<button class="btn" data-act="zone-shade" data-zid="${id}">${icon("sun", "sm")}Contar también su sombra</button>` : ""}
    <p class="how-to">${icon("info", "sm")}<span>${z.kind === "out" ? "Arrastralo hasta el pedazo que le falta a tu terreno y tirá del punto para darle su tamaño." : "Arrastrala en el plano hasta donde está. Tirá del punto de la esquina para darle su tamaño."}</span></p>
    <div class="actions">
      <button class="btn icon danger" data-act="zone-remove" data-zid="${id}" aria-label="Quitar ${k.the}">${icon("trash")}</button>
      <button class="btn primary" data-act="close">Listo</button>
    </div>`, () => { selectedZone = null; drawSpace({ keepSheet: true }); });
  drawSpace({ keepSheet: true });
}
function refreshZoneSheet(id) {
  const z = zoneById(id);
  if (!z || selectedZone !== id || !$("#zn-sum")) return;
  $("#zn-sum").textContent = zoneSize(z);
  $("#zn-plants").innerHTML = zonePlantsHTML(z);
  for (const [f] of ZONE_FIELDS) { const i = $(`#zn-${f}`); if (i && i !== document.activeElement) i.value = dec(z[f] / 100); }
  sheetBody.querySelectorAll('[data-act="zone-round"]').forEach((b) => b.setAttribute("aria-pressed", !!+b.dataset.v === !!z.round));
}
/* Typed measures: held inside the space, so any number gives a valid zone. */
document.addEventListener("change", (e) => {
  const f = e.target.dataset?.zf; if (!f) return;
  const z = zoneById(+e.target.dataset.zid); if (!z) return;
  const v = Math.round(Number(e.target.value.trim().replace(",", ".")) * 100);
  const side = f === "w" || f === "x" ? ["x", "w", space.w] : ["y", "l", space.l];
  if (!Number.isFinite(v)) { e.target.value = dec(z[f] / 100); return; }
  const next = f === side[1] ? { [f]: clamp(v, 10, side[2] - z[side[0]]) } : { [f]: clamp(v, 0, side[2] - z[side[1]]) };
  e.target.value = dec(next[f] / 100);
  if (next[f] !== z[f]) saveZone(z, next);
});

/* Which edge of the plan faces the midday sun (north in Mendoza, south
   north of the equator, turned by the space's orientation). */
function sunnyEdge() {
  const [ux, uy] = sunDir(sunAtClock(SOLAR_NOON).az);
  return Math.abs(uy) >= Math.abs(ux) ? (uy < 0 ? "top" : "bottom") : (ux < 0 ? "left" : "right");
}
/* Where a new shade starts. A wall runs along the sunny edge, just off the
   bed (the medianera); a tree stands outside near that edge; a roof or a
   cloth starts centred over about half the bed. Snapped to the grid. */
function newShadeRect(kind = "cloth") {
  const c = space.cell, sn = (v) => Math.round(v / c) * c;
  const W = space.w, L = space.l, edge = sunnyEdge();
  if (kind === "wall") {
    const t = 20;
    if (edge === "top") return { x: 0, y: -t, w: W, l: t };
    if (edge === "bottom") return { x: 0, y: L, w: W, l: t };
    if (edge === "left") return { x: -t, y: 0, w: t, l: L };
    return { x: W, y: 0, w: t, l: L };
  }
  if (kind === "tree") {
    const d = sn(clamp(Math.min(W, L) * 0.6, 150, 400)), r = d / 2;
    const at = { top: [W * 0.7, -r - 40], bottom: [W * 0.7, L + r + 40], left: [-r - 40, L * 0.3], right: [W + r + 40, L * 0.3] }[edge];
    return { x: sn(at[0] - r), y: sn(at[1] - r), w: d, l: d };
  }
  const w = clamp(sn(W * 0.45), Math.max(c, 10), W);
  const l = clamp(sn(L * 0.35), Math.max(c, 10), L);
  return { x: clamp(sn((W - w) / 2), 0, W - w), y: clamp(sn((L - l) / 2), 0, L - l), w, l };
}

/* ---------- details sheet ---------- */
/* S1: the size editor speaks the same limits and messages as the create
   form; app.js checks [data-msg] inputs on submit (form[data-validate])
   and the server's per-field errors land in the same slots. */
const SIZE_FIELDS = { w: "sz-w", l: "sz-l", depth: "sz-d" };
function sizeFormHTML() {
  const f = (id, label, val, hint, attrs) => `<div class="field"><label for="${id}">${label}</label><input id="${id}" value="${val}" ${attrs}><span class="hint">${hint}</span><p class="field-err" id="${id}-err" hidden></p></div>`;
  const side = 'inputmode="decimal" required data-min="0.3" data-max="100" data-msg="Tiene que medir entre 0,3 y 100 m."';
  return `<div class="disc" id="size-sp-disc">
      <button class="disc-btn" data-act="disc-toggle" aria-expanded="false" aria-controls="size-sp-body">Cambiar medidas${icon("chev", "sm")}</button>
      <div class="disc-body" id="size-sp-body"><div>
        <form id="size-form" class="form" data-validate novalidate>
          ${f("sz-w", "Ancho (m)", dec(space.w / 100), "Entre 0,3 y 100 m", side)}
          ${f("sz-l", "Largo (m)", dec(space.l / 100), "Entre 0,3 y 100 m", side)}
          <div class="field full"><label for="sz-d">Profundidad de tierra (cm)</label><input id="sz-d" value="${space.depth || ""}" inputmode="numeric" placeholder="Sin dato" data-min="1" data-max="300" data-int data-msg="La profundidad va de 1 a 300 cm."><span class="hint">Entre 1 y 300 cm. Vacío si no sabés.</span><p class="field-err" id="sz-d-err" hidden></p></div>
          <button class="btn primary full" type="submit">Guardar medidas</button>
        </form>
      </div></div>
    </div>`;
}
document.addEventListener("submit", (e) => {
  const form = e.target;
  if (form.id !== "size-form") return;
  const flagged = e.defaultPrevented; // app.js already marked a bad field
  e.preventDefault();
  if (flagged) return;
  if (offline()) { blockEdit(); return; }
  const m = (id) => Math.round(Number($(`#${id}`).value.trim().replace(",", ".")) * 100);
  const d = $("#sz-d").value.trim();
  const body = { w: m("sz-w"), l: m("sz-l"), depth: d ? +d : null };
  (async () => {
    try {
      applyResponse(await api(`/editar/`, "PATCH", body));
      toast("Medidas guardadas");
      openDetails();
    } catch (err) {
      const fields = err.fields || {};
      let first = null;
      for (const [k, id] of Object.entries(SIZE_FIELDS)) {
        const inp = $(`#${id}`);
        window.SaphiFieldError?.(inp, fields[k] || "");
        if (fields[k] && !first) first = inp;
      }
      if (first) first.focus(); else toast(err.message || "Algo salió mal.");
    }
  })();
});

function openDetails() {
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>${esc(space.name)}</h2><p class="muted">Detalles del espacio</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="panel glass">
      <div class="kv"><span>Superficie</span><span class="mono">${fmtM(space.w)} × ${fmtM(space.l)} m · ${fmt1(space.w * space.l / 1e4)} m²</span></div>
      <div class="kv"><span>Profundidad</span><span class="mono">${space.depth ? `${space.depth} cm` : "Sin dato"}</span></div>
    </div>
    ${sizeFormHTML()}
    <button class="row shd-kind shd-cta glass" data-act="ground">${zoneSwatch("pool")}<span class="grow"><b>Forma del terreno</b><span>${zones.length ? zones.map((z) => ZONE_KINDS[z.kind].name).filter((n, i, a) => a.indexOf(n) === i).join(", ") : "En L, con pileta, patio, camino o casa"}</span></span>${icon("chev", "sm go")}</button>
    <div class="disc" id="sun-disc">
      <button class="disc-btn" data-act="disc-toggle" aria-expanded="false" aria-controls="sun-body">Ver sombras${icon("chev", "sm")}</button>
      <div class="disc-body" id="sun-body"><div>
        <p style="font-size:14px">${sunSentence()}</p>
        ${shades.length ? `<div class="panel glass" style="padding:0 6px">${shades.map((sh) => `<button class="row shd-kind" data-act="shade-open" data-sid="${sh.id}"><span class="shd-swatch shd-${sh.kind}" aria-hidden="true"></span><span class="grow"><b>${SHADE_KINDS[sh.kind].name}</b><span>${shadeSummary(sh)}</span></span>${icon("chev", "sm go")}</button>`).join("")}</div>` : `<p class="muted" style="font-size:13px">Paredes, techos, árboles del vecino o una media sombra: dibujalos para saber cuánto sol le llega a cada planta.</p>`}
        <div class="shd-acts">
          <button class="btn sun-cta" data-act="sun-open">${icon("play", "sm")}Ver cómo se mueve la sombra</button>
          <button class="chip shd-add" data-act="shade-new">${icon("plus", "sm")}Agregar una sombra</button>
        </div>
        <p class="muted" style="font-size:13px">${state.sun.season_label === "hoy" ? "Hoy" : state.sun.season_label.replace(/^./, (c) => c.toUpperCase())} el sol sale cerca de las ${clockLabel(SUNRISE)}, está más alto a las ${clockLabel(SOLAR_NOON)} y se esconde cerca de las ${clockLabel(SUNSET)}.</p>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:44px">
          <span>Sombras del mediodía</span>
          <button class="switch" role="switch" aria-checked="${prefs.showShadows}" data-act="shadows" aria-label="Ver sombras del mediodía"></button>
        </div>
      </div></div>
    </div>
    <div class="ref-wrap">
      <button class="disc-btn" data-act="ref-pop" aria-expanded="false" aria-controls="ref-pop">Referencias${icon("info", "sm")}</button>
      <div class="legend ref-pop glass" id="ref-pop" role="note" aria-label="Referencias del plano">
        <span>${potGlyph()}En maceta: raíces y tierra aparte</span>
        <span><i class="lg-issue">!</i>Necesita atención, tocala</span>
        ${space.kind === "harvest" ? `<span><i class="lg-ready"></i>Lista para cosechar</span>` : ""}
        <span><i class="lg-good"></i>Buena pareja</span>
        <span><i class="lg-sel"></i>Seleccionada</span>
      </div>
    </div>
    <div class="section">
      <h2>Riego</h2>
      <div class="seg glass" role="group" aria-label="Riego de ${esc(space.name)}" style="grid-template-columns:1fr 1fr">
        ${[["manguera", "Manguera"], ["goteo", "Goteo"]].map(([v, l]) => `<button data-act="irrigation" data-v="${v}" aria-pressed="${space.irrigation === v}">${icon("drop", "sm")}${l}</button>`).join("")}
      </div>
    </div>`);
}

/* ---------- toast ---------- */
// The page-wide toast lives in base.html / app.js (window.SaphiToast).
function toast(msg, action, actionLabel = "Deshacer") {
  if (window.SaphiToast) window.SaphiToast(msg, action, actionLabel);
}

/* ---------- map key popover ---------- */
// "Referencias" grows its popover from the button that opened it: the
// transform-origin is the button's center, measured on open.
function setRefPop(on) {
  const pop = $("#ref-pop"), btn = $('[data-act="ref-pop"]');
  if (!pop || !btn) return;
  if (on) {
    const wrap = pop.parentElement.getBoundingClientRect(), br = btn.getBoundingClientRect();
    // offsetLeft/Top ignore the closed scale(.9), so the origin lands on
    // the button's icon whatever side the popover opens to
    pop.style.transformOrigin = `${br.right - wrap.left - 22 - pop.offsetLeft}px ${br.top + br.height / 2 - wrap.top - pop.offsetTop}px`;
  }
  pop.classList.toggle("open", on);
  btn.setAttribute("aria-expanded", on);
}
document.addEventListener("pointerdown", (e) => {
  const pop = $("#ref-pop");
  if (pop && pop.classList.contains("open") && !e.target.closest("#ref-pop, [data-act=\"ref-pop\"]")) setRefPop(false);
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") setRefPop(false); });

/* ---------- actions ---------- */
function defaultPot(p) { const c = cat(p); return clamp(Math.round(Math.max(p.sx, p.sy) * 0.6), 15, 60); }

/* A new plant "plants itself": grow the marker from a seed dot to its
   footprint. Added on the live node after the last redraw so the whole
   animation plays once (redraws would restart it). */
const plantIn = (uid) => {
  if (!reduceMotion()) document.querySelector(`.pl[data-uid="${uid}"]`)?.classList.add("planted");
};

/* data-act values that write to the server — all blocked while offline. */
const MUTATING = new Set(["place", "irrigation", "pot-on", "pot-mode", "pot-shape", "dup", "remove", "shade-add", "shade-hours", "shade-height", "shade-pct", "shade-remove", "zone-add", "zone-corner", "zone-round", "zone-remove", "zone-shade"]);

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const act = b.dataset.act, uid = b.dataset.uid ? +b.dataset.uid : null;
  const p = uid != null ? plantByUid(uid) : null;
  if (offline() && MUTATING.has(act)) { blockEdit(); return; }
  switch (act) {
    case "close": closeSheet(); break;
    case "add": openCatalog(); break;
    case "place": {
      placeNew(b.dataset.pid);
      break;
    }
    case "issues": openIssues(); break;
    case "ground": openGround(); break;
    case "sun-map": setSunMap(!sunMapOn); break;
    case "zone-open": openZone(+b.dataset.zid); break;
    case "zone-add": {
      const kind = b.dataset.kind, k = ZONE_KINDS[kind];
      if (!k) break;
      fail(async () => {
        const res = await api(`/zonas/`, "POST", { kind, ...newZoneRect(kind), round: false });
        viewMode = "top";
        applyResponse(res);
        history.push({ t: "zone-created", id: res.zone.id }); updateUndoBtn();
        closeSheet(true);
        openZone(res.zone.id);
        toast(kind === "out" ? "Tu terreno ya no es un rectángulo. Ajustá el recorte." : `${k.name} en el plano. Llevá su dibujo hasta donde está.`);
      });
      break;
    }
    case "zone-corner": {
      const z = zoneById(+b.dataset.zid); if (!z) break;
      saveZone(z, { x: b.dataset.v[1] === "r" ? space.w - z.w : 0, y: b.dataset.v[0] === "b" ? space.l - z.l : 0 });
      break;
    }
    case "zone-round": {
      const z = zoneById(+b.dataset.zid);
      if (z) saveZone(z, { round: b.dataset.v === "1" });
      break;
    }
    case "zone-remove": {
      const z = zoneById(+b.dataset.zid); if (!z) break;
      fail(async () => {
        const res = await api(`/zonas/${z.id}/`, "DELETE");
        history.push({ t: "zone-removed", data: { ...z } }); updateUndoBtn();
        zones = zones.filter((x) => x.id !== z.id);
        selectedZone = null;
        closeSheet(true); applyResponse(res);
        toast(`Quitaste ${ZONE_KINDS[z.kind].the}`, () => { undo(); });
      });
      break;
    }
    case "zone-shade": {
      const z = zoneById(+b.dataset.zid); if (!z) break;
      fail(async () => {
        const res = await api(`/sombras/`, "POST", { kind: "wall", x: z.x, y: z.y, w: z.w, l: z.l, h: 300 });
        applyResponse(res);
        history.push({ t: "shade-created", id: res.shade.id }); updateUndoBtn();
        closeSheet(true);
        openShade(res.shade.id);
        toast("Ahora Saphi tiene en cuenta su sombra. Ajustá la altura.");
      });
      break;
    }
    case "shade-new": openShadeKinds(); break;
    case "shade-open": openShade(+b.dataset.sid); break;
    case "shade-add": {
      const kind = b.dataset.kind, k = SHADE_KINDS[kind];
      if (!k) break;
      fail(async () => {
        const body = k.solid
          ? { kind, ...newShadeRect(kind), h: k.heights[1]?.[1] ?? k.heights[0][1] }
          : { kind, ...newShadeRect(kind), from: k.hours[0], to: k.hours[1], pct: 50 };
        const res = await api(`/sombras/`, "POST", body);
        viewMode = "top";
        applyResponse(res);
        history.push({ t: "shade-created", id: res.shade.id }); updateUndoBtn();
        closeSheet(true);
        openShade(res.shade.id);
        toast(k.solid ? `${k.name} en el plano. Ubicala donde está y mirá cómo se mueve su sombra.` : `${k.name} en el plano. Arrastrala hasta donde está puesta.`);
      });
      break;
    }
    case "shade-hours": {
      const sh = shadeById(+b.dataset.sid);
      if (sh) saveShade(sh, { from: +b.dataset.from, to: +b.dataset.to });
      break;
    }
    case "shade-height": {
      const sh = shadeById(+b.dataset.sid);
      if (sh && sh.h !== +b.dataset.v) saveShade(sh, { h: +b.dataset.v });
      break;
    }
    case "shade-pct": {
      const sh = shadeById(+b.dataset.sid);
      if (sh && sh.pct !== +b.dataset.v) saveShade(sh, { pct: +b.dataset.v });
      break;
    }
    case "shade-remove": {
      const sh = shadeById(+b.dataset.sid); if (!sh) break;
      fail(async () => {
        history.push({ t: "shade-removed", data: { ...sh } }); updateUndoBtn();
        applyResponse(await api(`/sombras/${sh.id}/`, "DELETE"));
        shades = shades.filter((x) => x.id !== sh.id);
        selectedShade = null;
        closeSheet(true); drawSpace();
        toast(`Quitaste ${SHADE_KINDS[sh.kind].the}`, () => { undo(); });
      });
      break;
    }
    case "details": openDetails(); break;
    case "irrigation":
      fail(async () => {
        const res = await api(`/editar/`, "PATCH", { irrigation: b.dataset.v });
        applyResponse(res); openDetails();
      });
      break;
    case "shadows":
      prefs.showShadows = !prefs.showShadows; savePrefs();
      b.setAttribute("aria-checked", prefs.showShadows);
      viewMode = "top"; drawSpace();
      break;
    case "undo": {
      const ub = $("#undo-btn");
      ub?.classList.add("rewinding");
      Promise.resolve(undo()).finally(() => setTimeout(() => ub?.classList.remove("rewinding"), 120));
      break;
    }
    case "roots":
      switchView(viewMode === "roots" ? "top" : "roots");
      break;
    case "sun-open": startSunPath(); break;
    case "sun-close": endSunPath(); break;
    case "sun-play": if (sunAnim) stopSun(); else playSun(); break;
    case "rt-pick": { // tap a row in "Raíces en este corte": highlight that species
      if (window.innerWidth < 900) { // one plant at a time: show it, up where the drawing is
        showRoots(uid).then(() => $("#stage").scrollIntoView({ block: "start", behavior: reduceMotion() ? "auto" : "smooth" }));
        break;
      }
      const pid = plantByUid(uid)?.pid;
      selected = selected != null && plantByUid(selected)?.pid === pid ? null : uid;
      drawSpace();
      break;
    }
    case "rt-step": {
      const line = [...rootsData.items].sort((a, b) => a.x - b.x);
      const next = line[line.findIndex((i) => i.uid === rootsUid) + Number(b.dataset.v)];
      if (next) showRoots(next.uid).then(() => {
        const again = document.querySelector(`.roots-pager [data-v="${b.dataset.v}"]`);
        (again?.disabled ? document.querySelector(".roots-pager button:not(:disabled)") : again)?.focus({ preventScroll: true });
      });
      break;
    }
    case "jump": {
      closeSheet(true); selected = uid; drawSpace();
      const g = document.querySelector(`.pl[data-uid="${uid}"]`);
      if (g) g.focus();
      break;
    }
    case "pot-on": if (p) {
      fail(async () => {
        pushPatch(p);
        const res = await api(`/plantas/${p.uid}/`, "PATCH", { pot: defaultPot(p) });
        applyResponse(res); toast(`${The(p.pid)} pasó a una maceta de ${res.placement.pot} cm`);
        if (selected === p.uid) openPlant(p.uid); else openIssues();
      });
      break;
    }
    case "pot-mode": if (p) {
      const on = b.dataset.v === "pot";
      if (!!p.pot === on) break;
      pushPatch(p);
      fail(async () => {
        const res = await api(`/plantas/${p.uid}/`, "PATCH", { pot: on ? defaultPot(p) : null });
        applyResponse(res);
        toast(on ? `${The(p.pid)} pasó a una maceta de ${res.placement.pot} cm` : `${The(p.pid)} volvió a la tierra`);
        openPlant(p.uid);
      });
      break;
    }
    case "pot-shape": if (p && potRound(p) !== (b.dataset.v === "round")) {
      if (offline()) { blockEdit(); break; }
      pushPatch(p);
      fail(async () => {
        applyResponse(await api(`/plantas/${p.uid}/`, "PATCH", { pot_shape: b.dataset.v }));
        await openPlant(p.uid);
        sheetBody.querySelector(`[data-act="pot-shape"][data-v="${b.dataset.v}"]`)?.focus({ preventScroll: true });
      });
      break;
    } break;
    case "stage": if (p) {
      if (offline()) { blockEdit(); break; }
      const at = sheetBody.scrollTop;
      pushPatch(p);
      fail(async () => {
        try {
          applyResponse(await api(`/plantas/${p.uid}/`, "PATCH", { stage_own: b.dataset.v }));
        } catch (err) { history.pop(); updateUndoBtn(); throw err; }
        await openPlant(p.uid);
        sheetBody.scrollTop = at;
        sheetBody.querySelector(`.stage-row [data-v="${b.dataset.v}"]`)?.focus({ preventScroll: true });
      });
      break;
    }
    case "stage-wait": if (p) {
      fail(async () => {
        applyResponse(await api(`/plantas/${p.uid}/`, "PATCH", { stage_own: p.stage_own, stage_seen: true }));
        toast("Dale, te volvemos a preguntar más adelante");
        openPlant(p.uid);
      });
      break;
    }
    case "ref-pop": setRefPop(!$("#ref-pop")?.classList.contains("open")); break;
    case "disc-toggle": {
      const d = b.closest(".disc"); d.classList.toggle("open");
      if (b.dataset.topic) openTopics.ids[d.classList.contains("open") ? "add" : "delete"](b.dataset.topic);
      b.setAttribute("aria-expanded", d.classList.contains("open")); break;
    }
    case "dup": if (p) {
      fail(async () => {
        const res = await api(`/plantas/`, "POST", { pid: p.pid, sx: p.sx, sy: p.sy, h: p.h, pot: p.pot, pot_shape: p.pot_shape, count: p.count });
        applyResponse(res);
        history.push({ t: "created", uid: res.placement.uid }); updateUndoBtn();
        closeSheet(true); selected = res.placement.uid; drawSpace();
        plantIn(res.placement.uid);
        toast(`Duplicaste ${the(p.pid)}`);
      });
      break;
    }
    case "remove": if (p) {
      fail(async () => {
        history.push({ t: "removed", data: { ...p } }); updateUndoBtn();
        applyResponse(await api(`/plantas/${p.uid}/`, "DELETE"));
        space.plants = space.plants.filter((q) => q.uid !== p.uid);
        closeSheet(true); selected = null; drawSpace();
        toast(`${The(p.pid)} quedó fuera del plano`, () => { /* toast undo */ undo(); });
      });
      break;
    }
    case "harvest-form": {
      const box = $("#harvest-form-box"); if (!box) break;
      if (box.innerHTML) { box.innerHTML = ""; break; }
      box.innerHTML = harvestFormHTML(uid);
      const f = $("#hv-date"); if (f) f.focus({ preventScroll: true });
      break;
    }
    case "harvest-save": if (p) {
      const raw = ($("#hv-amount")?.value || "").trim().replace(",", ".");
      const body = {
        date: $("#hv-date")?.value || "",
        amount: raw === "" ? null : +raw,
        unit: $("#hv-unit")?.value,
        note: $("#hv-note")?.value || "",
      };
      (async () => {
        try {
          const res = await api(`/plantas/${p.uid}/cosechas/`, "POST", body);
          const box = $("#harvest-box");
          if (box) box.innerHTML = harvestListHTML(res.harvests);
          const fb = $("#harvest-form-box"); if (fb) fb.innerHTML = "";
          toast(`Cosecha de ${the(p.pid)} registrada`);
        } catch (e2) {
          const err = $("#hv-err");
          if (err) { err.textContent = e2.message; err.hidden = false; }
          else toast(e2.message || "Algo salió mal.");
        }
      })();
      break;
    }
    case "harvest-del": if (p) {
      fail(async () => {
        const res = await api(`/plantas/${p.uid}/cosechas/${b.dataset.hid}/`, "DELETE");
        const box = $("#harvest-box");
        if (box) box.innerHTML = harvestListHTML(res.harvests);
      });
      break;
    }
  }
});

/* Scrubbing the sun path: paint the hour under the thumb; the sentence
   saying which plants are in shade waits until the thumb rests. */
document.addEventListener("input", (e) => {
  if (e.target.id !== "sun-time" || sunClock == null) return;
  if (sunAnim) { if (sunAnim.raf) cancelAnimationFrame(sunAnim.raf); if (sunAnim.timer) clearInterval(sunAnim.timer); sunAnim = null; setPlayBtn(false); }
  paintSun(+e.target.value);
  announceSun();
});

/* Exact hours for a shade: both selects send one PATCH; an impossible
   range ("from 18 to 9") is caught here with the same words as the API. */
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.id === "shd-h") {
    const sh = shadeById(+t.dataset.sid);
    if (sh && +t.value !== sh.h) saveShade(sh, { h: +t.value });
    return;
  }
  if (t.id !== "shd-from" && t.id !== "shd-to") return;
  const sh = shadeById(+t.dataset.sid); if (!sh) return;
  const from = +$("#shd-from").value, to = +$("#shd-to").value;
  if (from >= to) {
    const err = $("#shd-err");
    if (err) { err.textContent = "La hora de fin tiene que ser después de la de inicio."; err.hidden = false; }
    return;
  }
  saveShade(sh, { from, to });
});

/* ---------- init ---------- */
// /espacios/<id>/?vista=raices (the home card's "Ver raíces" door)
// opens straight into the roots view.
if (new URLSearchParams(location.search).get("vista") === "raices") viewMode = "roots";
if (new URLSearchParams(location.search).get("vista") === "sol") { sunMapOn = true; $("#sunmap-btn")?.setAttribute("aria-pressed", "true"); }
drawSpace();
// ?planta=<uid> (the "ya cambió de etapa" task) opens that plant's sheet
const askedFor = +new URLSearchParams(location.search).get("planta");
if (askedFor && plantByUid(askedFor)) openPlant(askedFor);
// ?plantar=<slug> ("Agregar" in the catalog) adds that plant once: the address
// is cleaned first, so reloading the page does not add another
const toPlant = new URLSearchParams(location.search).get("plantar");
if (toPlant) {
  window.history.replaceState(null, "", location.pathname);
  if (state.catalog.some((c) => c.slug === toPlant)) placeNew(toPlant);
}

/* One-time hint pointing at "Ver raíces" on a first visit, so the
   flagship view is found. It waits for the onboarding coach mark (its
   own once-only flag) to be dismissed, shows once per device, and goes
   away on its own, on tap, or when the roots view opens. */
const HINT_KEY = "saphi-roots-hint";
function rootsHint() {
  let seen = true;
  try { seen = !!localStorage.getItem(HINT_KEY); } catch (e) { /* private mode: skip the hint */ }
  const rb = $("#roots-btn");
  if (seen || !rb || viewMode === "roots") return;
  try { localStorage.setItem(HINT_KEY, "1"); } catch (e) { /* private mode */ }
  const tip = document.createElement("div");
  tip.className = "roots-hint";
  tip.setAttribute("role", "status");
  tip.innerHTML = `${icon("sprout", "sm")}<span>Tocá <b>Ver raíces</b> para ver qué pasa bajo tierra</span>`;
  // the bubble sits in the sandbox row (not inside the rail's glass card,
  // which is narrower), just above the rail; its tail points at the button
  const row = rb.closest(".sandbox-row"), rail = rb.closest(".tools");
  row.appendChild(tip);
  if (matchMedia("(min-width: 900px)").matches) {
    // on a computer the rail sits right under the title: hang below it
    tip.classList.add("under");
    tip.style.top = `${rail.offsetTop + rail.offsetHeight + 12}px`;
    tip.style.left = `${rail.offsetLeft + tip.offsetWidth / 2}px`; // starts with the rail
  } else tip.style.bottom = `${row.offsetHeight - rail.offsetTop + 12}px`;
  // offsets, not the bubble's rect: it is scaled down while it pops in
  const tipLeft = row.getBoundingClientRect().left + tip.offsetLeft - tip.offsetWidth / 2, bb = rb.getBoundingClientRect();
  tip.style.setProperty("--tail", `${bb.left + bb.width / 2 - tipLeft}px`);
  const bye = () => {
    tip.classList.add("bye");
    setTimeout(() => tip.remove(), reduceMotion() ? 0 : 200);
    rb.removeEventListener("click", bye);
  };
  tip.addEventListener("click", bye);
  rb.addEventListener("click", bye);
  setTimeout(bye, 7000);
}
const coach = $("#coach");
if (coach) {
  new MutationObserver((_, obs) => {
    if (!document.contains(coach)) { obs.disconnect(); rootsHint(); }
  }).observe(coach.parentElement, { childList: true });
} else {
  rootsHint();
}
let resizeT;
window.addEventListener("resize", () => {
  clearTimeout(resizeT);
  resizeT = setTimeout(() => drawSpace(), 120);
});
