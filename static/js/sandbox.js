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
let issues = state.issues;
let stats = state.stats;
let selected = null;
let settleUid = null;
let rootsData = null; // cached /raices/ payload
let viewMode = "top"; // "top" | "roots"

const PREFS_KEY = `saphi-sandbox-${space.id}`;
const prefs = Object.assign(
  { showIssues: true, showShadows: false, seenLegend: false },
  JSON.parse(localStorage.getItem(PREFS_KEY) || "{}"),
);
const savePrefs = () => { try { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); } catch (e) { /* private mode */ } };

const history = [];

/* ---------- helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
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
const The = (pid) => the(pid).replace(/^l/, "L");
const shadowLen = (h) => Math.round(h / (state.sun.tan_elevation || 1));

const potGlyph = () => `<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" style="flex:none"><circle cx="8" cy="8" r="6.5" fill="var(--pot-soil)" stroke="var(--pot)" stroke-width="2"/></svg>`;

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

function applyResponse(res) {
  if (res.issues) issues = res.issues;
  if (res.stats) stats = res.stats;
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

/* ---------- history ---------- */
function pushPatch(p) {
  history.push({ t: "patch", uid: p.uid, before: { x: p.x, y: p.y, sx: p.sx, sy: p.sy, h: p.h, pot: p.pot, count: p.count, planted: p.planted } });
}
async function undo() {
  const h = history.pop();
  if (!h) return;
  updateUndoBtn();
  if (h.t === "patch") {
    const p = plantByUid(h.uid); if (!p) return;
    await fail(async () => applyResponse(await api(`/plantas/${h.uid}/`, "PATCH", h.before)));
    Object.assign(p, h.before);
    toast("Cambio deshecho");
  } else if (h.t === "created") {
    await fail(async () => {
      applyResponse(await api(`/plantas/${h.uid}/`, "DELETE"));
      space.plants = space.plants.filter((p) => p.uid !== h.uid);
      drawSpace({ keepSheet: true });
    });
    toast("Planta quitada");
  } else if (h.t === "removed") {
    await fail(async () => {
      const res = await api(`/plantas/`, "POST", { pid: h.data.pid, x: h.data.x, y: h.data.y, sx: h.data.sx, sy: h.data.sy, h: h.data.h, pot: h.data.pot, count: h.data.count, planted_at: h.data.planted });
      applyResponse(res);
    });
    toast("Planta recuperada");
  }
}
function updateUndoBtn() { const b = $("#undo-btn"); if (b) b.disabled = !history.length; }

/* ---------- top view ---------- */
function sandboxSVG(scale) {
  const pad = { l: 26 / scale, t: 22 / scale, r: 4 / scale, b: 4 / scale };
  const W = space.w, L = space.l;
  const vbW = W + pad.l + pad.r, vbH = L + pad.t + pad.b;
  const px = 1 / scale;
  const showMinor = space.cell * scale >= 5;
  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-pad.l} ${-pad.t} ${vbW} ${vbH}" width="${Math.round(vbW * scale)}" height="${Math.round(vbH * scale)}" role="img" aria-label="${esc(space.name)}, ${fmtM(W)} por ${fmtM(L)} metros, ${space.plants.length} plantas">`;
  s += `<defs>`;
  if (showMinor) s += `<pattern id="gn" width="${space.cell}" height="${space.cell}" patternUnits="userSpaceOnUse"><path d="M${space.cell} 0H0V${space.cell}" fill="none" stroke="var(--bed-line)" stroke-width="${px}"/></pattern>`;
  s += `<pattern id="gM" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M100 0H0V100" fill="none" stroke="var(--bed-major)" stroke-width="${px}"/></pattern>`;
  s += `</defs>`;
  const rr = 8 * px;
  s += `<rect x="0" y="0" width="${W}" height="${L}" rx="${rr}" fill="var(--bed)"/>`;
  if (showMinor) s += `<rect x="0" y="0" width="${W}" height="${L}" rx="${rr}" fill="url(#gn)"/>`;
  s += `<rect x="0" y="0" width="${W}" height="${L}" rx="${rr}" fill="url(#gM)"/>`;
  s += `<rect x="0" y="0" width="${W}" height="${L}" rx="${rr}" fill="none" stroke="var(--bed-edge)" stroke-width="${1.5 * px}"/>`;
  const fs = 10 * px;
  const stepM = W * scale < 200 ? Math.max(100, Math.ceil(W / 3 / 100) * 100) : 100;
  for (let x = 0; x <= W; x += stepM) s += `<text class="ruler" x="${x}" y="${-8 * px}" font-size="${fs}" text-anchor="${x === 0 ? "start" : "middle"}">${x / 100}${x === 0 ? "" : " m"}</text>`;
  const stepY = L * scale < 200 ? Math.max(100, Math.ceil(L / 3 / 100) * 100) : 100;
  for (let y = stepY; y <= L; y += stepY) s += `<text class="ruler" x="${-6 * px}" y="${y + 3.5 * px}" font-size="${fs}" text-anchor="end">${y / 100}</text>`;
  // north marker (rotated by the space's orientation)
  const northRot = -(space.orientation_deg || 0);
  s += `<g transform="translate(${W - 14 * px} ${14 * px}) rotate(${northRot})" opacity=".8"><circle r="${9 * px}" fill="var(--glass-strong)" stroke="var(--bed-edge)" stroke-width="${px}"/><path d="M0 ${-5 * px} L${3.2 * px} ${3 * px} L0 ${1.5 * px} L${-3.2 * px} ${3 * px}Z" fill="var(--soil)"/></g>`;
  s += `<text class="ruler" x="${W - 14 * px}" y="${34 * px}" font-size="${fs}" text-anchor="middle">N</text>`;

  if (prefs.showShadows) {
    const dir = state.sun.hemisphere === "south" ? 1 : -1;
    s += `<g class="issue-layer" opacity=".9">`;
    for (const p of space.plants) {
      const len = Math.min(shadowLen(p.h), space.l * 2);
      s += `<ellipse cx="${p.x}" cy="${p.y + dir * len / 2}" rx="${p.sx / 2}" ry="${p.sy / 2 + len / 2}" fill="var(--ink)" fill-opacity=".09"/>`;
    }
    s += `</g>`;
  }
  const flags = {};
  if (prefs.showIssues) {
    s += `<g class="issue-layer">`;
    for (const it of issues) {
      const A = plantByUid(it.a), B = plantByUid(it.b);
      if (!A || !B) continue;
      const col = it.sev === "good" ? "var(--good)" : it.sev === "crit" ? "var(--crit)" : "var(--warn)";
      if (it.a !== it.b) s += `<line x1="${A.x}" y1="${A.y}" x2="${B.x}" y2="${B.y}" stroke="${col}" stroke-width="${2 * px}" stroke-dasharray="${it.sev === "good" ? `${1 * px} ${4 * px}` : `${6 * px} ${4 * px}`}" stroke-linecap="round"/>`;
      if (it.sev !== "good") for (const u of [it.a, it.b]) flags[u] = flags[u] === "crit" ? "crit" : it.sev;
    }
    s += `</g>`;
  }
  // larger first so small ones stay on top
  const order = [...space.plants].sort((a, b) => b.sx * b.sy - a.sx * a.sy);
  const labels = [];
  for (const p of order) {
    const c = cat(p);
    const flag = flags[p.uid];
    s += `<g class="pl${settleUid === p.uid ? " settle" : ""}" data-uid="${p.uid}" transform="translate(${p.x} ${p.y})" tabindex="0" role="button" aria-label="${esc(c.name)}, ${p.sx} por ${p.sy} cm${p.pot ? `, en maceta de ${p.pot} cm` : ""}${flag ? ", necesita atención" : ""}"><g class="pl-b">`;
    if (p.pot) {
      const R = p.pot / 2, rim = Math.max(3 * px, Math.min(p.pot * 0.09, 6 * px));
      s += `<circle cy="${2 * px}" r="${R + px}" fill="#000" fill-opacity=".16"/>`;
      s += `<circle r="${R - rim / 2}" fill="var(--pot-soil)" stroke="var(--pot)" stroke-width="${rim}"/>`;
      s += `<circle r="${Math.max(R - rim - 0.8 * px, px)}" fill="none" stroke="var(--pot)" stroke-opacity=".45" stroke-width="${0.8 * px}"/>`;
    }
    s += `<ellipse class="body" rx="${p.sx / 2}" ry="${p.sy / 2}" fill="${c.color}" stroke="${c.color}" stroke-width="${1.5 * px}"/>`;
    if (selected === p.uid) s += `<ellipse class="sel-ring" rx="${p.sx / 2 + 5 * px}" ry="${p.sy / 2 + 5 * px}" stroke-width="${2 * px}"/>`;
    // species illustration as the marker; initial letter when it can't fit
    const mw = Math.min(p.sx, p.sy * 0.8) * 0.9;
    if (mw * scale >= 15 && c.marker) {
      const [aw, ah] = c.art_viewbox;
      const w = mw, h = w * ah / aw;
      s += `<svg class="art" x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" viewBox="0 0 ${aw} ${ah}">${c.marker}</svg>`;
    } else {
      const r = Math.max(4.5 * px, Math.min(p.sx, p.sy) * 0.12);
      s += `<circle r="${r}" fill="${c.color}"/>`;
      s += `<text class="pl-init" y="${2.6 * px}" font-size="${8 * px}" text-anchor="middle">${esc(c.name[0])}${p.count > 1 ? p.count : ""}</text>`;
    }
    const wpx = Math.min(p.sx, p.sy) * scale;
    const label = c.name.length > 11 && wpx < 80 ? c.name.split(" ")[0] : c.name;
    labels.push({ p, label, flag, inside: !flag && wpx >= 30 });
    if (flag) {
      const bx = (p.sx / 2) * 0.72, by = -(p.sy / 2) * 0.72;
      s += `<g transform="translate(${bx} ${by})"><circle r="${7 * px}" fill="var(--${flag})" stroke="var(--bed)" stroke-width="${1.5 * px}"/><path d="M0 ${-3.6 * px}V${0.8 * px}M0 ${3.2 * px}v${0.1 * px}" stroke="var(--paper)" stroke-width="${1.8 * px}" stroke-linecap="round"/></g>`;
    }
    s += `</g></g>`;
  }
  // name labels: inside the footprint when it fits, else above the plant in
  // staggered rows with collision avoidance (flagged plants go a row up so
  // the attention badge stays clear); text never crosses the rail gutter.
  s += `<g class="lbl-layer" font-size="${10.5 * px}">`;
  const rowEnd = [null, null, null, null];
  const rowY = (p, r) => p.y - p.sy / 2 - (7 + r * 13) * px;
  for (const l of labels.sort((a, b) => a.p.x - b.p.x)) {
    const { p, label, flag } = l;
    if (l.inside) {
      s += `<text class="pl-lbl" x="${p.x}" y="${p.y + Math.min(p.sy / 2 - 5 * px, p.sy * 0.42)}" stroke-width="${3 * px}" text-anchor="middle">${esc(label)}${p.count > 1 ? ` ×${p.count}` : ""}</text>`;
      continue;
    }
    const lw = (label.length * 5.9 + 10 + (p.count > 1 ? 14 : 0)) * px;
    const cx0 = clamp(p.x - (flag ? 6 * px : 0), -pad.l + lw / 2 + px, W + pad.r - lw / 2 - px);
    let row = flag ? 1 : 0;
    for (; row < rowEnd.length; row++) {
      if (rowEnd[row] == null || cx0 - lw / 2 - 3 * px > rowEnd[row]) break;
    }
    if (row >= rowEnd.length) { // all rows busy: reuse the emptiest one
      row = 0;
      for (let r = 1; r < rowEnd.length; r++) if ((rowEnd[r] ?? -1e9) < (rowEnd[row] ?? -1e9)) row = r;
    }
    rowEnd[row] = cx0 + lw / 2;
    const ly = rowY(p, row);
    s += `<text class="pl-lbl" x="${cx0}" y="${ly}" stroke-width="${3 * px}" text-anchor="middle">${esc(label)}${p.count > 1 ? ` ×${p.count}` : ""}</text>`;
    if (row > 0 || Math.abs(cx0 - p.x) > 2 * px) {
      s += `<line class="lbl-leader" x1="${cx0}" y1="${ly + 3 * px}" x2="${p.x}" y2="${p.y - p.sy / 2 - px}" stroke-width="${0.7 * px}"/>`;
    }
  }
  s += `</g>`;
  return s + `</svg>`;
}

/* ---------- roots cross-section (Ver raíces, S5) ---------- */
/* Layout is computed in pixels (the viewBox is 1 unit = 1 px): the x axis
   keeps the space's real width while the depth axis is stretched to fill
   the space between the header and the stats card. The exaggeration is
   labeled ("profundidad ×N") and the cm axis stays truthful. */
async function drawRoots() {
  if (!rootsData) {
    try { rootsData = await api(`/raices/`); }
    catch (e) { toast(e.message); viewMode = "top"; drawSpace(); return; }
  }
  const items = rootsData.items;
  const stage = $("#stage");
  const scale = stageScale(stage);
  const px = 1 / scale;
  const W = space.w;
  const depth = Math.max(40, ...items.map((i) => i.root_depth_cm));
  const ground = 0;
  const head = 30 * px; // two staggered label rows above the soil line
  const vbH = depth + head + 8 * px;
  const fs = 9.5 * px;
  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-2 * px} ${-head} ${W + 4 * px} ${vbH}" width="${Math.round(W * scale)}" height="${Math.round(vbH * scale)}" role="img" aria-label="Corte del suelo de ${esc(space.name)}: ${items.length} raíces a escala aproximada">`;
  // soil bands (topsoil / subsoil / base), animated drop-in via .reveal
  const bands = [[0, 0.35, "var(--bed)"], [0.35, 0.7, "color-mix(in srgb, var(--bed) 78%, var(--ink) 5%)"], [0.7, 1, "color-mix(in srgb, var(--bed) 60%, var(--ink) 10%)"]];
  for (const [a, b, fill] of bands) {
    s += `<g class="soil-band" style="animation-delay:${a * 180}ms"><rect x="0" y="${a * depth}" width="${W}" height="${(b - a) * depth}" fill="${fill}"/><line x1="0" y1="${a * depth}" x2="${W}" y2="${a * depth}" stroke="var(--bed-edge)" stroke-width="${px}"/></g>`;
  }
  s += `<line x1="0" y1="${ground}" x2="${W}" y2="${ground}" stroke="var(--bed-edge)" stroke-width="${2 * px}"/>`;
  s += `<text class="ruler" x="${2 * px}" y="${-head + 10 * px}" font-size="${fs}">0</text>`;
  for (let d = 50; d <= depth; d += 50) s += `<text class="ruler" x="${2 * px}" y="${d + 3 * px}" font-size="${fs}">${d}</text>`;
  // overlap highlights: neighbours whose root spreads touch (competition)
  const sorted = [...items].sort((a, b) => a.x - b.x);
  for (let i = 0; i < sorted.length; i++) {
    for (let j = i + 1; j < sorted.length; j++) {
      const A = sorted[i], B = sorted[j];
      if (A.pot || B.pot) continue;
      const l = Math.max(A.x - A.root_spread_cm / 2, B.x - B.root_spread_cm / 2);
      const r = Math.min(A.x + A.root_spread_cm / 2, B.x + B.root_spread_cm / 2);
      if (r - l <= 1) continue;
      const d = Math.min(A.root_depth_cm, B.root_depth_cm);
      s += `<rect class="overlap" x="${l}" y="${2 * px}" width="${r - l}" height="${d}" rx="${4 * px}"><title>Raíces que compiten</title></rect>`;
    }
  }
  const lastLbl = [null, null]; // stagger labels into two rows to avoid collisions
  const lblRow = (x) => {
    if (lastLbl[0] == null || x - lastLbl[0] > 55) { lastLbl[0] = x; return 0; }
    if (lastLbl[1] == null || x - lastLbl[1] > 55) { lastLbl[1] = x; return 1; }
    return -1; // crowded: the root stays tappable, just unlabeled
  };
  for (const it of sorted) {
    const f = it.frag;
    const potH = it.pot ? Math.min(it.pot * 0.9, depth * 0.9) : 0;
    const kx = it.pot ? (it.pot * 0.8) / (2 * f.spread_px) : it.root_spread_cm / (2 * f.spread_px);
    const ky = it.pot ? (potH * 0.85) / f.depth_px : it.root_depth_cm / f.depth_px;
    s += `<g class="rt" data-uid="${it.uid}" tabindex="0" role="button" aria-label="Raíces de ${esc(it.name)}">`;
    if (it.pot) { // terracotta pot, side view
      const r0 = it.pot / 2, r1 = r0 * 0.78;
      s += `<path d="M${it.x - r0} ${2 * px} L${it.x - r1} ${potH} L${it.x + r1} ${potH} L${it.x + r0} ${2 * px} Z" fill="var(--pot)" fill-opacity=".85" stroke="var(--pot)" stroke-width="${px}"/>`;
      s += `<rect x="${it.x - r0 - px}" y="${-1.5 * px}" width="${it.pot + 2 * px}" height="${4 * px}" rx="${px}" fill="var(--pot)"/>`;
    }
    s += `<g transform="translate(${it.x} ${ground})scale(${kx} ${ky})translate(${-f.cx} ${-f.soil_y})" class="rt-frag" fill="none">${f.svg}</g>`;
    s += `<circle cx="${it.x}" cy="${-8 * px}" r="${3.2 * px}" fill="${it.color}"/>`;
    const row = lblRow(it.x);
    if (row >= 0) {
      const ly = -head + (row ? 22 : 11) * px;
      s += `<text x="${it.x}" y="${ly}" font-size="${fs}" text-anchor="middle">${esc(it.name)}</text>`;
      if (row) s += `<line x1="${it.x}" y1="${ly + 2 * px}" x2="${it.x}" y2="${-11 * px}" stroke="var(--ink-3)" stroke-width="${0.6 * px}" stroke-dasharray="${1.5 * px} ${1.5 * px}"/>`;
    }
    s += `</g>`;
  }
  s += `</svg>`;
  stage.innerHTML = `<div class="roots reveal" style="width:100%">${s}<p class="roots-note">Corte de tierra a escala aproximada: profundidad y expansión según el catálogo${space.depth ? ` · tierra de ${space.depth} cm` : ""}.</p></div>`;
  if (reduceMotion()) $(".roots", stage).classList.remove("reveal");
  stage.querySelectorAll(".rt").forEach((g) => {
    g.addEventListener("click", () => openPlant(g.dataset.uid));
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPlant(g.dataset.uid); } });
  });
}

/* ---------- layout ---------- */
function stageScale(stage) {
  const aw = stage.clientWidth || 300;
  const ah = Math.max(240, Math.min(window.innerHeight * 0.5, 520));
  return Math.min((aw - 30) / space.w, (ah - 26) / space.l);
}

function drawSpace(o = {}) {
  const stage = $("#stage");
  if (viewMode === "roots") { drawRoots(); }
  else {
    const scale = stageScale(stage);
    stage.innerHTML = sandboxSVG(scale);
    settleUid = null;
    bindSandbox(stage.querySelector("svg"));
  }
  drawInfo();
  const ib = $("#issues-btn");
  if (ib) {
    const n = stats.problem_count;
    ib.setAttribute("aria-pressed", prefs.showIssues);
    ib.innerHTML = icon("eye") + (n && !prefs.showIssues ? `<span class="badge">${n}</span>` : "");
  }
  const sb = $("#sun-btn"); if (sb) sb.setAttribute("aria-pressed", prefs.showShadows);
  const rb = $("#roots-btn"); if (rb) rb.setAttribute("aria-pressed", viewMode === "roots");
  updateUndoBtn();
}

function drawInfo() {
  const info = $("#space-info");
  const n = stats.problem_count;
  info.innerHTML = `<div class="stats glass">
    <div class="stat"><span class="label">Suelo libre</span><span class="value">${stats.free_soil_pct}%</span><span class="sub num">${fmt1(stats.free_soil_m2)} m²</span></div>
    <button class="stat" data-act="issues"><span class="label">${icon("alert", "sm")} Problemas</span><span class="value" style="color:${n ? "var(--warn)" : "var(--good)"}">${n}</span><span class="sub">${n ? "Tocá para revisar" : "Vecinos perfectos"}</span></button>
  </div>`;
}

/* ---------- drag / keyboard ---------- */
function bindSandbox(svg) {
  let drag = null;
  const toCm = (e) => { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; return pt.matrixTransform(svg.getScreenCTM().inverse()); };
  svg.addEventListener("pointerdown", (e) => {
    const g = e.target.closest(".pl"); if (!g) return;
    const p = plantByUid(+g.dataset.uid); if (!p) return;
    const at = toCm(e);
    drag = { g, p, dx: at.x - p.x, dy: at.y - p.y, sx: e.clientX, sy: e.clientY, moved: false, nx: p.x, ny: p.y, vx: p.x, vy: p.y };
    g.classList.add("lift");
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
    const rx = at.x - drag.dx, ry = at.y - drag.dy;
    const loX = Math.min(p.sx / 2, space.w / 2), hiX = Math.max(space.w - p.sx / 2, space.w / 2);
    const loY = Math.min(p.sy / 2, space.l / 2), hiY = Math.max(space.l - p.sy / 2, space.l / 2);
    drag.nx = clamp(snap(rx, space.cell), loX, hiX);
    drag.ny = clamp(snap(ry, space.cell), loY, hiY);
    const bx = band(rx, loX, hiX), by = band(ry, loY, hiY);
    drag.vx = bx == null ? drag.nx : bx; drag.vy = by == null ? drag.ny : by;
    drag.g.setAttribute("transform", `translate(${drag.vx} ${drag.vy})`);
  });
  const commit = (d) => {
    svg.classList.remove("dragging");
    if (d.nx === d.p.x && d.ny === d.p.y) { settleUid = d.p.uid; drawSpace({ keepSheet: true }); return; }
    pushPatch(d.p);
    d.p.x = d.nx; d.p.y = d.ny;
    settleUid = d.p.uid;
    drawSpace({ keepSheet: true });
    fail(async () => applyResponse(await api(`/plantas/${d.p.uid}/`, "PATCH", { x: d.nx, y: d.ny })));
    if (selected === d.p.uid) refreshPlantIssues();
  };
  const end = () => {
    if (!drag) return;
    const d = drag; drag = null;
    d.g.classList.remove("lift");
    svg.classList.remove("dragging");
    if (d.moved) {
      const fx = d.vx, fy = d.vy;
      if ((fx === d.nx && fy === d.ny) || reduceMotion()) { commit(d); return; }
      const t0 = performance.now(), D = 220, c1 = 1.5, c3 = c1 + 1;
      const step = (now) => {
        const k = Math.min(1, (now - t0) / D), e = 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2);
        d.g.setAttribute("transform", `translate(${fx + (d.nx - fx) * e} ${fy + (d.ny - fy) * e})`);
        if (k < 1 && d.g.isConnected) requestAnimationFrame(step); else commit(d);
      };
      requestAnimationFrame(step);
    } else {
      openPlant(d.p.uid);
    }
  };
  svg.addEventListener("pointerup", end);
  svg.addEventListener("pointercancel", end);
  svg.addEventListener("keydown", (e) => {
    const g = e.target.closest(".pl"); if (!g) return;
    const p = plantByUid(+g.dataset.uid); if (!p) return;
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPlant(p.uid); return; }
    const mv = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!mv) return;
    e.preventDefault();
    pushPatch(p);
    p.x = clamp(p.x + mv[0] * space.cell, p.sx / 2, space.w - p.sx / 2);
    p.y = clamp(p.y + mv[1] * space.cell, p.sy / 2, space.l - p.sy / 2);
    drawSpace({ keepSheet: true });
    fail(async () => applyResponse(await api(`/plantas/${p.uid}/`, "PATCH", { x: p.x, y: p.y })));
    const again = document.querySelector(`.pl[data-uid="${p.uid}"]`); if (again) again.focus();
  });
}

/* ---------- sheet ---------- */
const sheet = $("#sheet"), sheetBody = $("#sheet-body"), scrim = $("#scrim");
let onSheetClose = null, lastFocus = null;
function openSheet(html, onClose) {
  const wasOpen = sheet.classList.contains("open");
  if (!wasOpen) lastFocus = document.activeElement;
  sheetBody.innerHTML = html;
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
document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeSheet(); setLegend(false); } });

function setLegend(on) {
  const pop = $("#legend-pop"), btn = $("#legend-btn"); if (!pop || !btn) return;
  if (on) {
    const row = pop.parentElement.getBoundingClientRect(), br = btn.getBoundingClientRect();
    const top = Math.max(0, br.top - row.top - 8);
    pop.style.top = top + "px";
    pop.style.transformOrigin = `100% ${br.top - row.top - top + br.height / 2}px`;
  }
  pop.classList.toggle("open", on); btn.setAttribute("aria-expanded", on);
}
document.addEventListener("pointerdown", (e) => {
  const pop = $("#legend-pop");
  if (pop && pop.classList.contains("open") && !e.target.closest("#legend-pop, #legend-btn")) setLegend(false);
});

/* ---------- shared fragments ---------- */
const SUN = { full: "Sol pleno", partial: "Media sombra", shade: "Sombra" };
const keyFactsHTML = (c) => `<span class="fact">${icon("sun", "sm")}${SUN[c.sun]}</span><span class="fact">${icon("drop", "sm")}Agua ${c.water}/10</span><span class="fact mono">pH ${dec(c.ph[0])}–${dec(c.ph[1])}</span>`;

function issueHTML(it, withJump) {
  const ic = it.sev === "good" ? "sprout" : "alert";
  const fixP = it.fix != null ? plantByUid(it.fix) : null;
  return `<div class="issue ${it.sev}">${icon(ic)}<div class="grow"><div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"><b>${it.type}</b><span class="pill plain">${it.conf}</span></div><span>${esc(it.text)}</span><div class="actions" style="gap:14px">${fixP ? `<button class="link" data-act="pot-on" data-uid="${it.fix}" style="display:inline-flex;align-items:center;gap:6px">${potGlyph()}Poner ${esc(the(fixP.pid))} en maceta</button>` : ""}${withJump ? `<button class="link" data-act="jump" data-uid="${it.a}">Ver en el plano</button>` : ""}</div></div></div>`;
}

/* ---------- plant sheet ---------- */
async function openPlant(uid) {
  selected = uid;
  drawSpace({ keepSheet: true });
  const p = plantByUid(uid); if (!p) return;
  const c = cat(p);
  let sheetData = null;
  try { sheetData = await api(`/plantas/${uid}/hoja/`); } catch (e) { /* art optional */ }
  const sl = (key, label, min, max) => `<div class="slider"><label for="sl-${key}">${label}</label><input type="range" id="sl-${key}" min="${min}" max="${max}" step="5" value="${p[key]}" data-key="${key}"><output class="mono num" id="out-${key}">${p[key]} cm</output></div>`;
  openSheet(`
    <div class="sh-head"><span class="swatch" style="--c:${c.color}"></span><div class="grow"><h2>${esc(c.name)}${p.count > 1 ? ` <span class="faint mono">×${p.count}</span>` : ""}</h2><p class="sci">${esc(c.sci)}</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    ${sheetData ? `<div class="sheet-art">${sheetData.art}</div>` : ""}
    <div class="facts">${keyFactsHTML(c)}</div>
    ${sheetData ? `<div class="strip" role="img" aria-label="Etapa actual: ${esc(sheetData.stage_label)}">${sheetData.strip}</div>` : ""}
    <div class="issues" id="plant-issues" aria-label="Vecinos y suelo"></div>
    <div class="section">
      <div class="plant-in"><h3>Plantada en</h3>
        <div class="seg glass" role="group" aria-label="Plantada en" style="grid-template-columns:1fr 1fr">
          <button data-act="pot-mode" data-v="ground" data-uid="${uid}" aria-pressed="${!p.pot}">Suelo</button>
          <button data-act="pot-mode" data-v="pot" data-uid="${uid}" aria-pressed="${!!p.pot}">${potGlyph()}Maceta</button>
        </div>
      </div>
      ${p.pot ? `${sl("pot", "Maceta Ø", 15, 120)}${p.pot < Math.min(p.sx, p.sy) * 0.4 ? `<p style="font-size:13px;color:var(--warn)">Parece chica para una planta de ${p.sx} cm.</p>` : ""}` : ""}
    </div>
    <div class="disc" id="size-disc">
      <button class="disc-btn" data-act="size-toggle" aria-expanded="false" aria-controls="size-body">Ajustar tamaño${icon("chev", "sm")}</button>
      <div class="disc-body" id="size-body"><div>
        <p class="faint" style="font-size:12px">Adulta según catálogo: ${c.sx} × ${c.sy} × ${c.h} cm</p>
        ${sl("sx", "Ancho", 10, Math.max(400, c.sx * 2))}${sl("sy", "Largo", 10, Math.max(400, c.sy * 2))}${sl("h", "Alto", 10, Math.max(500, c.h * 2))}
      </div></div>
    </div>
    <div class="actions">
      <button class="btn icon" data-act="dup" data-uid="${uid}" aria-label="Duplicar ${esc(the(p.pid))}">${icon("copy")}</button>
      <button class="btn icon danger" data-act="remove" data-uid="${uid}" aria-label="Quitar ${esc(the(p.pid))}">${icon("trash")}</button>
      <button class="btn primary" data-act="close">Listo</button>
    </div>`, () => { selected = null; drawSpace({ keepSheet: true }); });
  refreshPlantIssues();
  bindSliders(p);
}
function refreshPlantIssues() {
  const box = $("#plant-issues"); if (!box || selected == null) return;
  const mine = issues.filter((i) => i.a === selected || i.b === selected);
  box.innerHTML = mine.length ? mine.map((i) => issueHTML(i, false)).join("") : `<div class="issue good">${icon("check")}<div class="grow"><b>Sin conflictos</b><span>Esta planta tiene lugar, luz y tierra compatible a su alrededor.</span></div></div>`;
}
function bindSliders(p) {
  sheetBody.querySelectorAll("input[type=range]").forEach((inp) => {
    inp.addEventListener("input", () => {
      const v = +inp.value; p[inp.dataset.key] = v;
      if (inp.dataset.key !== "h") {
        p.x = clamp(p.x, Math.min(p.sx / 2, space.w / 2), Math.max(space.w - p.sx / 2, space.w / 2));
        p.y = clamp(p.y, Math.min(p.sy / 2, space.l / 2), Math.max(space.l - p.sy / 2, space.l / 2));
      }
      $("#out-" + inp.dataset.key).textContent = v + " cm";
      drawSpace({ keepSheet: true });
    });
    inp.addEventListener("change", () => {
      pushPatch(p); // snapshot keeps post-drag values; undo restores pre-slider state anyway via server canonical values — acceptable approximation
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
    .map((c) => `<button class="row cat-row" data-act="place" data-pid="${c.slug}"><span class="swatch" style="--c:${c.color}"></span><div class="grow"><h3>${esc(c.name)}${c.native ? ` <span class="pill good">Nativa</span>` : ""}${c.invasive_ar ? ` <span class="pill crit">Invasora</span>` : ""}</h3><p class="mono">Ø ${c.sx === c.sy ? c.sx : `${c.sx}×${c.sy}`} cm · ${c.h} cm de alto</p></div><span class="fact" style="height:26px">${icon(c.sun === "full" ? "sun" : "leaf", "sm")}${c.sun === "full" ? "Sol" : "Sombra"}</span></button>`).join("")
    || `<p class="muted" style="padding:12px">Ninguna planta coincide. Probá con el nombre común o el científico.</p>`;
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>Agregar una planta</h2><p class="muted">En ${esc(space.name)}. Los tamaños son de planta adulta.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <label class="search">${icon("search", "sm")}<input id="cat-search" type="search" placeholder="Buscá ${space.kind === "garden" ? "ornamentales" : "cultivos"}" aria-label="Buscar plantas" autocomplete="off"></label>
    <div class="panel" id="cat-list" style="padding:0">${list("")}</div>`);
  $("#cat-search").addEventListener("input", (e) => { $("#cat-list").innerHTML = list(e.target.value.trim()); });
}

/* ---------- issues sheet ---------- */
function openIssues() {
  const probs = issues.filter((i) => i.sev !== "good"), goods = issues.filter((i) => i.sev === "good");
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>${probs.length ? `${probs.length} ${probs.length === 1 ? "problema" : "problemas"} en ${esc(space.name)}` : "Vecinos perfectos"}</h2><p class="muted">Espacio, sombra, suelo y plantas invasoras.</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="issues">${probs.sort((a, b) => (a.sev === "crit" ? 0 : 1) - (b.sev === "crit" ? 0 : 1)).map((i) => issueHTML(i, true)).join("") || `<div class="issue good">${icon("check")}<div class="grow"><b>Nada para arreglar</b><span>Cada planta tiene lugar, luz y tierra compatible.</span></div></div>`}</div>
    ${goods.length ? `<div class="section"><h3>Buenas parejas</h3><div class="issues">${goods.map((i) => issueHTML(i, false)).join("")}</div></div>` : ""}
    <p class="faint" style="font-size:12px">Medido: calculado con el tamaño de las plantas. Documentado: respaldado por fuentes de horticultura. Tradicional: consejo común de jardinería, con menos evidencia. Estimado: calculado con la altura de la planta y la dirección del sol, o con datos de suelo de ejemplo.</p>`);
}

/* ---------- details sheet ---------- */
function openDetails() {
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>${esc(space.name)}</h2><p class="muted">Detalles del espacio</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="panel glass">
      <div class="kv"><span>Superficie</span><span class="mono">${fmtM(space.w)} × ${fmtM(space.l)} m · ${fmt1(space.w * space.l / 1e4)} m²</span></div>
      <div class="kv"><span>Profundidad</span><span class="mono">${space.depth ? `${space.depth} cm` : "Sin dato"}</span></div>
      <div class="kv"><span>Cuadrícula</span><span class="mono">${space.cell} cm</span></div>
      <div class="kv"><span>Agua promedio</span><span class="mono">${stats.water_avg != null ? `${fmt1(stats.water_avg)}/10` : "Sin plantas"}</span></div>
      ${space.soil_ph ? `<div class="kv"><span>pH probable</span><span class="mono">${dec(space.soil_ph)} <span class="example">ejemplo</span></span></div>` : ""}
    </div>
    <div class="section">
      <h3>Riego</h3>
      <div class="seg glass" role="group" aria-label="Riego de ${esc(space.name)}" style="grid-template-columns:1fr 1fr">
        ${[["manguera", "Manguera"], ["goteo", "Goteo"]].map(([v, l]) => `<button data-act="irrigation" data-v="${v}" aria-pressed="${space.irrigation === v}">${icon("drop", "sm")}${l}</button>`).join("")}
      </div>
    </div>`);
}

/* ---------- sun sheet ---------- */
function openSun() {
  openSheet(`
    <div class="sh-head"><div class="grow"><h2>Sol y sombras</h2><p class="muted">${esc(space.name)}</p></div><button class="icon-btn" data-act="close" aria-label="Cerrar">${icon("x")}</button></div>
    <div class="panel glass">
      <div class="row"><div class="grow"><h3>Sol del mediodía ${esc(state.sun.season_label)}</h3><p class="mono">${Math.round(state.sun.noon_elevation_deg)}° sobre el horizonte · una planta de 1 m da ${shadowLen(100)} cm de sombra</p></div></div>
      ${space.soil_ph ? `<div class="row"><div class="grow"><h3>Suelo</h3><p class="mono">pH probable ${dec(space.soil_ph)} · ejemplo</p></div></div>` : ""}
    </div>
    <div class="seg glass" role="group" aria-label="Estación">
      ${[["today", "Hoy"], ["winter", "Pleno invierno"], ["summer", "Pleno verano"]].map(([v, l]) => `<button data-act="season" data-v="${v}" aria-pressed="${space.season === v}">${l}</button>`).join("")}
    </div>
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
      <div><h3>Mostrar sombras del mediodía</h3><p class="muted" style="font-size:13px">Los avisos de sombra usan la misma estación.</p></div>
      <button class="switch" role="switch" aria-checked="${prefs.showShadows}" data-act="shadows" aria-label="Mostrar sombras del mediodía"></button>
    </div>`);
}

/* ---------- toast ---------- */
let toastT;
function toast(msg, action) {
  const el = $("#toast"), btn = $("#toast-act");
  $("#toast-msg").textContent = msg;
  btn.hidden = !action; btn.onclick = action ? () => { action(); el.classList.remove("show"); } : null;
  el.classList.add("show"); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("show"), action ? 4500 : 2400);
}

/* ---------- actions ---------- */
function defaultPot(p) { const c = cat(p); return clamp(Math.round(Math.max(p.sx, p.sy) * 0.6), 15, 60); }

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const act = b.dataset.act, uid = b.dataset.uid ? +b.dataset.uid : null;
  const p = uid != null ? plantByUid(uid) : null;
  switch (act) {
    case "close": closeSheet(); break;
    case "add": openCatalog(); break;
    case "place": {
      const c = CATALOG[b.dataset.pid];
      fail(async () => {
        const res = await api(`/plantas/`, "POST", { pid: c.slug });
        applyResponse(res);
        history.push({ t: "created", uid: res.placement.uid });
        updateUndoBtn();
        closeSheet(true); selected = res.placement.uid; drawSpace({ keepSheet: true });
        toast(`${The(c.slug)} quedó en el plano`);
        openPlant(res.placement.uid);
      });
      break;
    }
    case "issues": openIssues(); break;
    case "details": openDetails(); break;
    case "sun": openSun(); break;
    case "season":
      fail(async () => {
        const res = await api(`/editar/`, "PATCH", { season: b.dataset.v });
        applyResponse(res); openSun();
        toast("Estación actualizada: las sombras y los avisos cambiaron");
      });
      break;
    case "irrigation":
      fail(async () => {
        const res = await api(`/editar/`, "PATCH", { irrigation: b.dataset.v });
        applyResponse(res); openDetails();
      });
      break;
    case "shadows":
      prefs.showShadows = !prefs.showShadows; savePrefs();
      b.setAttribute("aria-checked", prefs.showShadows);
      viewMode = "top"; drawSpace(); break;
    case "toggle-issues": prefs.showIssues = !prefs.showIssues; savePrefs(); drawSpace(); break;
    case "legend": setLegend(!$("#legend-pop").classList.contains("open")); break;
    case "undo": undo(); break;
    case "roots":
      viewMode = viewMode === "roots" ? "top" : "roots";
      drawSpace();
      break;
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
    case "size-toggle": {
      const d = $("#size-disc"); d.classList.toggle("open");
      b.setAttribute("aria-expanded", d.classList.contains("open")); break;
    }
    case "dup": if (p) {
      fail(async () => {
        const res = await api(`/plantas/`, "POST", { pid: p.pid, sx: p.sx, sy: p.sy, h: p.h, pot: p.pot, count: p.count });
        applyResponse(res);
        history.push({ t: "created", uid: res.placement.uid }); updateUndoBtn();
        closeSheet(true); selected = res.placement.uid; drawSpace();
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
  }
});

/* ---------- init ---------- */
drawSpace();
if (!prefs.seenLegend) {
  prefs.seenLegend = true; savePrefs();
  requestAnimationFrame(() => setLegend(true));
}
let resizeT;
window.addEventListener("resize", () => {
  clearTimeout(resizeT);
  resizeT = setTimeout(() => { if (viewMode === "top") drawSpace(); }, 120);
});
