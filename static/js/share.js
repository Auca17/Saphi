/* "Compartí tu patio" — the share sheet.
 *
 * Self-contained module used by the sandbox toolbar and the Jardín /
 * Cosecha space cards: it injects its own scrim + sheet (reusing the
 * app's .sheet/.scrim look via css/share.css), creates the link over the
 * owner API, and wires the actions: copy, WhatsApp, postal download,
 * name opt-in and revoke — plus the Web Share API when available.
 */

const $ = (s, r = document) => r.querySelector(s);
const ic = (id) => `<svg class="ic sm" aria-hidden="true"><use href="#i-${id}"/></svg>`;

let shell = null;
let state = null; /* { spaceId, url, showName } */

function csrf() {
  const meta = $('meta[name="csrf"]');
  if (meta) return meta.content;
  const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

async function post(spaceId, path, body = {}) {
  const res = await fetch(`/api/espacios/${spaceId}/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error("No se pudo compartir. Probá de nuevo.");
  return res.json();
}

function sheet() {
  if (shell) return shell;
  shell = document.createElement("div");
  shell.innerHTML = `
    <div class="scrim" id="share-scrim" hidden></div>
    <div class="sheet" id="share-sheet" role="dialog" aria-modal="true" aria-hidden="true" aria-label="Compartir">
      <span class="grab" aria-hidden="true"></span>
      <div class="sheet-body" id="share-body"></div>
    </div>`;
  document.body.appendChild(shell);
  $("#share-scrim").addEventListener("click", close);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") close();
  });
  /* Same drag affordance as the sandbox sheet: the grab strip tracks the
     finger 1:1, pull-down past the threshold dismisses, pull-up snaps to
     the .full height. */
  const s = $("#share-sheet"), grab = s.querySelector(".grab");
  let startY = 0, dy = 0, grabbing = false;
  grab.addEventListener("pointerdown", (e) => {
    if (!s.classList.contains("open")) return;
    grabbing = true; startY = e.clientY; dy = 0;
    grab.setPointerCapture(e.pointerId);
    s.classList.add("dragging");
  });
  grab.addEventListener("pointermove", (e) => {
    if (!grabbing) return;
    dy = e.clientY - startY;
    const y = dy > 0 ? dy : s.classList.contains("full") ? 0 : dy * 0.25;
    s.style.transform = `translateY(${y}px)`;
  });
  const release = () => {
    if (!grabbing) return;
    grabbing = false;
    s.classList.remove("dragging");
    s.style.transform = "";
    if (dy > Math.min(160, s.offsetHeight * 0.35)) close();
    else if (dy < -72 && !s.classList.contains("full")) s.classList.add("full");
    else if (dy > 72 && s.classList.contains("full")) s.classList.remove("full");
  };
  grab.addEventListener("pointerup", release);
  grab.addEventListener("pointercancel", release);
  return shell;
}

function open() {
  const s = $("#share-sheet"), scrim = $("#share-scrim");
  scrim.hidden = false;
  requestAnimationFrame(() => scrim.classList.add("show"));
  s.classList.add("open");
  s.setAttribute("aria-hidden", "false");
  $("#share-body").scrollTop = 0;
  setTimeout(() => {
    const f = $("#share-body").querySelector("button, a");
    if (f) f.focus({ preventScroll: true });
  }, 60);
}

function close() {
  const s = $("#share-sheet"), scrim = $("#share-scrim");
  if (!s || !s.classList.contains("open")) return;
  s.classList.remove("open");
  s.setAttribute("aria-hidden", "true");
  scrim.classList.remove("show");
  setTimeout(() => {
    if (!s.classList.contains("open")) scrim.hidden = true;
  }, 160);
}

function note(btn, msg) {
  /* In-sheet feedback: flip the action's label for a moment. */
  const prev = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = msg;
  setTimeout(() => {
    btn.disabled = false;
    btn.innerHTML = prev;
  }, 1600);
}

function sheetHtml({ url, show_name: showName }) {
  const wa =
    "https://wa.me/?text=" +
    encodeURIComponent(`Mirá cómo armé mi patio con Saphi: ${url}`);
  return `
    <div class="sh-head">
      <div class="grow">
        <h2>Compartí tu patio</h2>
        <p class="share-sub muted">Quien tenga el link puede ver el plano. Nadie puede editarlo ni ver tus datos.</p>
      </div>
      <button class="icon-btn" data-sact="close" aria-label="Cerrar">${ic("x")}</button>
    </div>
    ${
      navigator.share
        ? `<button class="btn primary" data-sact="native">${ic("share")}Compartir</button>`
        : `<a class="btn primary" href="${wa}" target="_blank" rel="noopener">${ic("chat")}Mandar por WhatsApp</a>
           <button class="btn" data-sact="copy">${ic("copy")}Copiar link</button>`
    }
    <a class="btn" href="${url}postal.png" download>${ic("download")}Descargar imagen</a>
    <div class="share-disc">
      <button class="share-more" data-sact="more" aria-expanded="false" aria-controls="share-more-body">Más opciones${ic("chev")}</button>
      <div class="share-more-body" id="share-more-body"><div>
        <label class="share-name">
          <input type="checkbox" data-sact="name" ${showName ? "checked" : ""}>
          <span>Mostrar mi nombre en la página</span>
        </label>
        <button class="btn share-danger" data-sact="revoke">${ic("trash")}Dejar de compartir</button>
      </div></div>
    </div>`;
}

async function openFor(spaceId) {
  sheet();
  const data = await post(spaceId, "compartir/");
  state = { spaceId, url: data.url, showName: data.show_name };
  $("#share-body").innerHTML = sheetHtml(data);
  open();
}

/* Entry points: any element with data-share="<space_id>". */
document.addEventListener("click", (e) => {
  const trigger = e.target.closest("[data-share]");
  if (trigger) {
    e.preventDefault();
    openFor(trigger.dataset.share).catch((err) => {
      sheet();
      $("#share-body").innerHTML = `<p class="share-err">${err.message}</p>`;
      open();
    });
    return;
  }

  const b = e.target.closest("#share-sheet [data-sact]");
  if (!b || !state) return;
  switch (b.dataset.sact) {
    case "close":
      close();
      break;
    case "native":
      navigator.share({
        title: "Mi patio en Saphi",
        text: "Mirá cómo armé mi patio con Saphi",
        url: state.url,
      }).catch(() => {});
      break;
    case "copy":
      navigator.clipboard
        .writeText(state.url)
        .then(() => note(b, `${ic("check")}¡Copiado!`))
        .catch(() => {
          window.prompt("Copiá el link:", state.url);
        });
      break;
    case "more": {
      const d = b.closest(".share-disc");
      d.classList.toggle("open");
      b.setAttribute("aria-expanded", d.classList.contains("open"));
      break;
    }
    case "name":
      post(state.spaceId, "compartir/", { show_name: b.checked }).catch(() => {
        b.checked = !b.checked;
      });
      break;
    case "revoke":
      post(state.spaceId, "compartir/revocar/")
        .then(() => {
          state = null;
          close();
        })
        .catch(() => note(b, "No se pudo. Probá de nuevo."));
      break;
  }
});
