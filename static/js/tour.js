/* First-steps tour of the plan: five short stops on the real screen, not a
   slideshow. Each stop lights one control; "try it" stops wait for the
   person to tap the real thing (or "Siguiente", nobody gets stuck).
   Runs once after the guided setup and again from Perfil → "Ver el
   tutorial". Finishing or skipping clears user.coach_mark on the server. */
(function () {
  "use strict";
  var box = document.getElementById("coach");
  if (!box) return;
  var $ = function (s) { return document.querySelector(s); };
  var title = $("#coach-title"), text = $("#coach-text"), next = $("#coach-next");
  var skip = box.querySelector('[data-act="coach-done"]');
  var card = box.querySelector(".coach-card"), light = box.querySelector(".coach-light");
  var dots = box.querySelector(".dots"), sheet = $("#sheet");

  // `tap`: what the person may touch at this stop. `done`: said after they did.
  var steps = [
    { at: "#stage", title: "Este es tu espacio", text: "Cada dibujo es una planta, del tamaño que va a tener de grande." },
    { at: "#stage .pl", tap: "#stage .pl", sheet: true, title: "Tocá una planta", text: "Se abre su ficha: cuánta agua y cuánto sol quiere." },
    { at: "#roots-btn", tap: "#roots-btn", title: "Mirá bajo tierra", text: "Tocá Ver raíces: ahí se ve si se pelean por el lugar.", done: "Así crecen las raíces. Si dos plantas se molestan, te avisamos." },
    { at: '.tools [data-act="add"]', title: "Sumá otra planta", text: "Con este botón elegís de la lista. Podés deshacer cualquier cambio." },
    { at: ".nav .n-inicio", title: "Cada día, mirá Inicio", text: "Ahí te decimos qué hacer hoy. Nada más que eso." },
  ].filter(function (s) { return $(s.at); });

  var i = 0, tried = false, away = false, raf = 0;
  dots.innerHTML = steps.map(function () { return "<i></i>"; }).join("");

  function place() {
    raf = 0;
    // after "Ver raíces" the news is the drawing, not the button
    var el = $(tried ? "#stage" : steps[i].at);
    if (!el || away) return;
    var r = el.getBoundingClientRect(), vh = window.innerHeight, vw = window.innerWidth;
    // small plants still get a light big enough to see and touch
    var pad = 8, w = Math.max(r.width + pad * 2, 56), h = Math.max(r.height + pad * 2, 56);
    var x = Math.max(4, r.left + r.width / 2 - w / 2), y = Math.max(4, r.top + r.height / 2 - h / 2);
    w = Math.min(w, vw - x - 4); h = Math.min(h, vh - y - 4);
    light.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + w + "px;height:" + h + "px;border-radius:" + Math.min(28, h / 2) + "px";
    // the card takes the roomier side, so it never covers what it points at
    var c = card.offsetHeight, below = vh - (y + h), gap = 14;
    var top = below >= c + gap * 2 ? y + h + gap : y >= c + gap * 2 ? y - c - gap : vh - c - gap;
    card.style.top = Math.max(gap, Math.min(top, vh - c - gap)) + "px";
  }
  function replace() { if (!raf) raf = requestAnimationFrame(place); }

  function show(n) {
    i = n; tried = false;
    var s = steps[i], el = $(s.at), last = i === steps.length - 1;
    title.textContent = s.title; text.textContent = s.text;
    box.classList.toggle("try", !!s.tap);
    next.textContent = last ? "Listo" : "Siguiente";
    skip.hidden = last;
    dots.setAttribute("aria-label", "Paso " + (i + 1) + " de " + steps.length);
    Array.prototype.forEach.call(dots.children, function (d, k) { d.className = k === i ? "on" : ""; });
    el.scrollIntoView({ block: "center", behavior: "instant" });
    place();
    next.focus({ preventScroll: true });
  }

  function leaveRoots() {
    var rb = $("#roots-btn");
    if (rb && rb.getAttribute("aria-pressed") === "true") rb.click();
  }
  function advance() {
    if (tried && steps[i].at === "#roots-btn") { tried = false; leaveRoots(); }
    if (i + 1 < steps.length) show(i + 1); else finish();
  }
  function finish() {
    try { localStorage.setItem("saphi-roots-hint", "1"); } catch (e) { /* private mode */ }
    window.removeEventListener("pointerdown", guard, true);
    window.removeEventListener("click", guard, true);
    window.removeEventListener("resize", replace);
    window.removeEventListener("scroll", replace, true);
    document.removeEventListener("keydown", keys, true);
    watch.disconnect();
    box.remove();
    window.scrollTo({ top: 0, behavior: "instant" });
    // offline or a failed request only means the tour shows once more
    fetch(box.dataset.seen, {
      method: "POST", headers: { "X-CSRFToken": $('meta[name="csrf"]').content },
    }).catch(function () {});
  }

  // Only the lit control answers while the tour is on: a stray tap must not
  // move a plant or leave the page.
  function guard(e) {
    // clicks made by code (leaveRoots) are not taps
    if (away || !e.isTrusted || box.contains(e.target)) return;
    var s = steps[i];
    if (s.tap && !tried && e.target.closest && e.target.closest(s.tap)) {
      if (e.type === "click" && !s.sheet) {
        tried = true;
        box.classList.remove("try");
        // the roots drawing is taller than the plan and pushes the button
        // away: bring its top into view once it has been drawn
        setTimeout(function () {
          text.textContent = s.done;
          $("#stage").scrollIntoView({ block: "start", behavior: "instant" });
          next.focus({ preventScroll: true });
          replace();
        }, 60);
      }
      return;
    }
    e.preventDefault(); e.stopPropagation();
  }
  function keys(e) {
    if (away) return;
    if (e.key === "Escape") { e.stopPropagation(); finish(); return; }
    if (e.key !== "Tab") return;
    // Tab cycles between the card and, at a "try it" stop, the lit control
    var s = steps[i], ring = [skip.hidden ? null : skip, next, s.tap && !tried ? $(s.tap) : null].filter(Boolean);
    var at = ring.indexOf(document.activeElement);
    e.preventDefault();
    ring[(at + (e.shiftKey ? -1 : 1) + ring.length) % ring.length].focus();
  }

  // While a plant's sheet is open the tour steps aside; closing it moves on.
  var watch = new MutationObserver(function () {
    var open = sheet.classList.contains("open");
    if (open === away) return;
    away = open; box.hidden = open;
    if (!open && steps[i].sheet) advance(); else replace();
  });
  if (sheet) watch.observe(sheet, { attributes: true, attributeFilter: ["class"] });

  window.addEventListener("pointerdown", guard, true);
  window.addEventListener("click", guard, true);
  window.addEventListener("resize", replace);
  window.addEventListener("scroll", replace, true);
  document.addEventListener("keydown", keys, true);
  next.addEventListener("click", advance);
  skip.addEventListener("click", finish);

  box.hidden = false;
  show(0);
})();
