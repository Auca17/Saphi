/* Saphi app shell — small progressive-enhancement behaviors:
   - Hoy list: optimistic check draw, fold-to-tray on done, counter tick
   - Day sheet: bottom sheet with scrim, Esc and grab-handle drag-to-close
   - Login: per-digit code cells + success transition into the app
   - Logros: one-time leaf confetti on a fresh unlock
   - Shared UX (prototype parity): toast with undo, click spark,
     peak-end done moment, entrance stagger, compact appbar, tour words
   Everything degrades to plain POST + full reload without JS. */
(function () {
  "use strict";

  var reduced = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* --- Shared: toast, spark, done moment ------------------------------ */

  // One toast per page (base.html): slides from the top; an optional
  // action ("Deshacer") keeps it up longer.
  var toastT;
  function toast(msg, action, actionLabel, ms) {
    var el = document.getElementById("toast");
    if (!el) return;
    var btn = document.getElementById("toast-act");
    document.getElementById("toast-msg").textContent = msg;
    btn.hidden = !action;
    if (action && actionLabel) btn.textContent = actionLabel;
    btn.onclick = action ? function () { action(); el.classList.remove("show"); } : null;
    el.classList.remove("show");
    void el.offsetWidth;
    el.classList.add("show");
    clearTimeout(toastT);
    toastT = setTimeout(function () { el.classList.remove("show"); }, ms || (action ? 4500 : 2400));
  }
  window.SaphiToast = toast;

  // Click spark: 8 short dashes burst around a point. Decorative only.
  function spark(el) {
    if (!el || reduced) return;
    var r = el.getBoundingClientRect();
    var s = document.createElement("span");
    s.className = "spark";
    s.setAttribute("aria-hidden", "true");
    s.style.left = (r.left + r.width / 2) + "px";
    s.style.top = (r.top + r.height / 2) + "px";
    // rays start just outside the control's edge (a 44 px button: 25 px)
    // and fly ~14 px further, so the burst never hides under the button
    s.style.setProperty("--r0", (Math.min(r.width, r.height) / 2 + 3) + "px");
    for (var i = 0; i < 8; i++) {
      var d = document.createElement("i");
      d.style.setProperty("--a", (i * 45) + "deg");
      s.appendChild(d);
    }
    document.body.appendChild(s);
    setTimeout(function () { s.remove(); }, 420);
  }
  window.SaphiSpark = spark;
  // Primary actions spark the instant they are touched: pointerdown fires
  // on Android touch, mouse and pen alike, before the click (and before
  // any sheet the click opens). Task checks spark from the submit handler
  // below, only when the task becomes done.
  document.addEventListener("pointerdown", function (e) {
    if (!e.isPrimary || (e.pointerType === "mouse" && e.button !== 0)) return;
    var b = e.target.closest && e.target.closest(".btn.primary, .tool.primary, .hs-roots, .tool.tag");
    if (b && !b.disabled) spark(b);
  }, { passive: true });

  // Peak-end: a short check-drawing moment when the day's last task is done.
  var doneT;
  function doneMoment() {
    var el = document.getElementById("done-moment");
    if (!el) return;
    el.classList.remove("show");
    void el.offsetWidth;
    document.getElementById("done-msg").textContent = "Todo listo por hoy";
    el.classList.add("show");
    clearTimeout(doneT);
    doneT = setTimeout(function () { el.classList.remove("show"); }, 2200);
  }
  window.SaphiDoneMoment = doneMoment;

  /* --- Hoy list ------------------------------------------------------ */

  function hoyPanel() { return document.getElementById("today-panel"); }

  function pulse(el) {
    if (!el) return;
    el.classList.remove("tick");
    void el.offsetWidth;
    el.classList.add("tick");
  }

  function tickHoy(delta) {
    var el = document.getElementById("hoy-count");
    if (!el) return;
    var m = el.textContent.match(/(\d+)\s*\/\s*(\d+)/);
    if (!m) return;
    el.textContent = (parseInt(m[1], 10) + delta) + "/" + m[2];
    pulse(el);
  }

  function tickDone(delta) {
    var el = document.getElementById("done-count");
    if (!el) return;
    var box = el.closest(".done-box");
    var n = Math.max(0, parseInt(el.textContent, 10) + delta);
    el.textContent = n;
    if (box) box.hidden = n === 0;
    pulse(el);
  }

  // Pending (not yet done) tasks today, server-seeded on the panel.
  function tickPending(delta) {
    var panel = hoyPanel();
    if (!panel || !panel.hasAttribute("data-pending")) return -1;
    var n = Math.max(0, (parseInt(panel.getAttribute("data-pending"), 10) || 0) + delta);
    panel.setAttribute("data-pending", n);
    return n;
  }

  function doneList(create) {
    var panel = hoyPanel();
    if (!panel) return null;
    var box = panel.querySelector(".done-box");
    if (!box && create) {
      var stg = panel.querySelector(".stg");
      var label = panel.getAttribute("data-done-label") || "Hechas hoy";
      box = document.createElement("details");
      box.className = "done-box";
      box.innerHTML = "<summary><span></span>" +
        "<span class=\"num\" id=\"done-count\">0</span>" +
        "<svg class=\"ic sm chev\" aria-hidden=\"true\"><use href=\"#i-chev\"/></svg>" +
        "</summary><div class=\"done-list\"></div>";
      box.querySelector("summary span").textContent = label;
      if (stg && stg.nextSibling) panel.insertBefore(box, stg.nextSibling);
      else panel.appendChild(box);
    }
    if (box && box.hidden) box.hidden = false;
    return box ? box.querySelector(".done-list") : null;
  }

  function collapseRow(row, after) {
    if (reduced) { after(); return; }
    row.style.overflow = "hidden";
    row.style.maxHeight = row.offsetHeight + "px";
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        row.style.transition =
          "max-height .22s var(--ease-in), opacity .18s var(--ease-in), " +
          "padding .22s var(--ease-in), margin .22s var(--ease-in)";
        row.style.maxHeight = "0";
        row.style.opacity = "0";
        row.style.paddingTop = "0";
        row.style.paddingBottom = "0";
        row.style.marginTop = "0";
        row.style.marginBottom = "0";
        setTimeout(after, 230);
      });
    });
  }

  // Optimistic check draw while the toggle request is in flight.
  var flying = new Map();
  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (!(form instanceof HTMLFormElement)) return;
    var check = form.querySelector(".check");
    if (!check) return;
    var row = check.closest(".row");
    var willBe = !(row && row.classList.contains("task-done"));
    var prev = check.getAttribute("aria-checked");
    check.setAttribute("aria-checked", willBe ? "true" : "false");
    // squash on tap + the checkmark draws; the strike-through fades in
    check.classList.remove("just");
    void check.offsetWidth;
    check.classList.add("just");
    setTimeout(function () { check.classList.remove("just"); }, 400);
    if (row) {
      row.classList.toggle("striking", willBe);
      row.classList.toggle("unstriking", !willBe);
    }
    if (willBe) spark(check);
    flying.set(form, { check: check, prev: prev, row: row });
  });
  function revertCheck(e) {
    var el = e.detail && e.detail.elt;
    if (!(el instanceof HTMLFormElement)) return;
    var st = flying.get(el);
    if (st) {
      st.check.setAttribute("aria-checked", st.prev || "false");
      if (st.row) st.row.classList.remove("striking", "unstriking");
      flying.delete(el);
    }
  }
  document.body.addEventListener("htmx:sendError", revertCheck);
  document.body.addEventListener("htmx:responseError", revertCheck);
  document.body.addEventListener("htmx:afterRequest", function (e) {
    if (e.detail && e.detail.successful && e.detail.elt) flying.delete(e.detail.elt);
  });

  // The satisfying part: intercept the row swap and animate it.
  document.body.addEventListener("htmx:beforeSwap", function (e) {
    var panel = hoyPanel();
    var target = e.detail && e.detail.target;
    if (!panel || !target || !panel.contains(target)) return;
    var row = target.closest && target.closest(".row");
    if (!row) return;
    var frag = e.detail.fragment;
    var newRow = frag && frag.querySelector && frag.querySelector(".row");
    e.detail.shouldSwap = false;
    var title = (row.querySelector("h3") || row).textContent.trim();
    if (newRow && newRow.classList.contains("task-done")) {
      collapseRow(row, function () {
        var list = doneList(true);
        if (list) list.prepend(newRow); else panel.appendChild(newRow);
        tickDone(1);
        tickHoy(1);
        var left = tickPending(-1);
        toast("Hecha: " + title, function () {
          var f = newRow.querySelector("form");
          if (f && document.contains(f)) f.requestSubmit();
        });
        if (left === 0) doneMoment();
      });
    } else if (newRow) {
      collapseRow(row, function () {
        var stg = panel.querySelector(".stg");
        (stg || panel).appendChild(newRow);
        tickDone(-1);
        tickHoy(-1);
        tickPending(1);
      });
    } else {
      collapseRow(row, function () { row.remove(); });
    }
  });

  /* --- Day sheet ------------------------------------------------------ */

  var daySheet = document.getElementById("day-sheet");
  var dayBody = document.getElementById("day-sheet-body");
  var dayScrim = document.getElementById("day-scrim");
  var lastFocus = null;

  function openDaySheet() {
    if (!daySheet) return;
    lastFocus = document.activeElement;
    dayScrim.hidden = false;
    daySheet.setAttribute("aria-hidden", "false");
    requestAnimationFrame(function () {
      dayScrim.classList.add("show");
      daySheet.classList.add("open");
      dayBody.classList.add("enter");
      setTimeout(function () { dayBody.classList.remove("enter"); }, 500);
      var f = dayBody.querySelector("button, a");
      if (f) f.focus({ preventScroll: true });
    });
  }

  function closeDaySheet() {
    if (!daySheet || !daySheet.classList.contains("open")) return;
    daySheet.classList.remove("open");
    dayScrim.classList.remove("show");
    daySheet.setAttribute("aria-hidden", "true");
    setTimeout(function () {
      dayScrim.hidden = true;
      dayBody.innerHTML = "";
      daySheet.style.transform = "";
    }, 160);
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
  }
  window.SaphiSheet = { close: closeDaySheet, open: openDaySheet };

  if (daySheet) {
    dayScrim.addEventListener("click", closeDaySheet);
    /* Close buttons inside swapped panels: no inline onclick under CSP. */
    daySheet.addEventListener("click", function (e) {
      if (e.target.closest("[data-sheet-close]")) closeDaySheet();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeDaySheet();
    });

    var drag = null;
    daySheet.addEventListener("pointerdown", function (e) {
      if (!daySheet.classList.contains("open")) return;
      if (window.matchMedia("(width >= 900px)").matches) return; // a centred dialog there
      var onGrab = e.target.closest && e.target.closest(".grab");
      var atTop = dayBody.scrollTop <= 0 &&
        !(e.target.closest && e.target.closest("button, a, input, select, textarea"));
      if (!(onGrab || atTop)) return;
      drag = { y0: e.clientY, t0: performance.now(), dy: 0 };
      try { daySheet.setPointerCapture(e.pointerId); } catch (err) { /* capture is best-effort */ }
      daySheet.classList.add("dragging");
    });
    daySheet.addEventListener("pointermove", function (e) {
      if (!drag) return;
      var dy = e.clientY - drag.y0;
      if (dy < 0) dy *= 0.3; // rubber-band above the resting spot
      drag.dy = dy;
      daySheet.style.transform = "translateY(" + dy + "px)";
    });
    function endDrag(e) {
      if (!drag) return;
      var v = (e.clientY - drag.y0) / Math.max(1, performance.now() - drag.t0);
      daySheet.classList.remove("dragging");
      var go = drag.dy > 90 || v > 0.45;
      drag = null;
      if (go) closeDaySheet();
      else daySheet.style.transform = "";
    }
    daySheet.addEventListener("pointerup", endDrag);
    daySheet.addEventListener("pointercancel", endDrag);
  }

  document.body.addEventListener("htmx:afterSwap", function (e) {
    if (e.target === dayBody || e.detail && e.detail.elt === dayBody) openDaySheet();
  });

  /* --- Login: per-digit code cells ------------------------------------- */

  function initCodeCells() {
    var input = document.querySelector(".code-input");
    if (!input || input.dataset.cellsReady) return;
    input.dataset.cellsReady = "1";
    var form = input.closest("form");
    var cells = document.createElement("div");
    cells.className = "code-cells";
    cells.setAttribute("role", "group");
    cells.setAttribute("aria-label", input.getAttribute("aria-label") || "Código");
    var boxes = [];
    for (var i = 0; i < 6; i++) {
      var b = document.createElement("input");
      b.type = "text";
      b.inputMode = "numeric";
      b.maxLength = 1;
      b.autocomplete = "off";
      b.setAttribute("aria-label", "Dígito " + (i + 1) + " de 6");
      cells.appendChild(b);
      boxes.push(b);
    }
    input.parentNode.insertBefore(cells, input);
    // hidden (not .visually-hidden): .field input's width:100% would
    // otherwise keep a measurable, overflowing box
    input.hidden = true;
    input.tabIndex = -1;
    input.removeAttribute("required");
    input.removeAttribute("pattern");
    input.removeAttribute("minlength");
    input.setAttribute("aria-hidden", "true");

    var v = (input.value || "").replace(/\D/g, "").slice(0, 6);
    v.split("").forEach(function (d, i) { boxes[i].value = d; });

    function sync() {
      input.value = boxes.map(function (b) { return b.value; }).join("");
      return input.value;
    }
    boxes.forEach(function (b, i) {
      b.addEventListener("input", function () {
        b.value = b.value.replace(/\D/g, "").slice(0, 1);
        if (b.value && i < 5) boxes[i + 1].focus();
        cells.classList.remove("shake");
        if (sync().length === 6 && form) {
          form.querySelectorAll("button[type=submit]").forEach(function (btn) { btn.classList.add("on"); });
          form.requestSubmit();
        }
      });
      b.addEventListener("keydown", function (e) {
        if (e.key === "Backspace" && !b.value && i > 0) { boxes[i - 1].focus(); e.preventDefault(); }
        if (e.key === "ArrowLeft" && i > 0) { boxes[i - 1].focus(); e.preventDefault(); }
        if (e.key === "ArrowRight" && i < 5) { boxes[i + 1].focus(); e.preventDefault(); }
      });
      b.addEventListener("paste", function (e) {
        e.preventDefault();
        var t = (e.clipboardData || window.clipboardData).getData("text")
          .replace(/\D/g, "").slice(0, 6);
        t.split("").forEach(function (d, j) { if (i + j < 6) boxes[i + j].value = d; });
        var next = Math.min(i + t.length, 5);
        boxes[next].focus();
        if (sync().length === 6 && form) form.requestSubmit();
      });
      b.addEventListener("focus", function () { b.select(); });
    });
    // a bounced submit replays the shake + refocuses the first empty cell
    if (form && form.querySelector(".err")) {
      cells.classList.add("shake");
      var empty = boxes.find(function (b) { return !b.value; });
      (empty || boxes[0]).focus();
    }
  }

  document.addEventListener("DOMContentLoaded", initCodeCells);
  document.body.addEventListener("htmx:afterSwap", initCodeCells);

  // success: cells flush green, a sprout takes over, then we follow the
  // server's redirect target ourselves
  document.body.addEventListener("htmx:beforeOnLoad", function (e) {
    var form = e.target;
    if (!(form instanceof HTMLFormElement) || form.id !== "code-form") return;
    var dest = e.detail.xhr && e.detail.xhr.getResponseHeader("HX-Redirect");
    if (!dest) return;
    e.preventDefault();
    var box = document.getElementById("code-box");
    if (box) box.classList.add("code-ok");
    var ov = document.createElement("div");
    ov.className = "login-done";
    ov.innerHTML = "<div class=\"login-done-card\"><svg class=\"ic big\" aria-hidden=\"true\">" +
      "<use href=\"#i-sprout\"/></svg><p>¡Ya estás adentro!</p></div>";
    document.body.appendChild(ov);
    requestAnimationFrame(function () { ov.classList.add("show"); });
    setTimeout(function () { window.location.href = dest; }, reduced ? 120 : 1050);
  });

  /* --- Logros: one-time leaf confetti on a fresh unlock ----------------- */

  function confetti() {
    if (reduced) return;
    var colors = ["var(--leaf)", "var(--good)", "var(--warn)", "var(--soil)"];
    var host = document.createElement("div");
    host.className = "confetti";
    host.setAttribute("aria-hidden", "true");
    for (var i = 0; i < 26; i++) {
      var s = document.createElement("i");
      s.className = i % 3 === 0 ? "conf-petal" : "conf-leaf";
      s.style.left = (3 + Math.random() * 94) + "%";
      s.style.setProperty("--c", colors[i % colors.length]);
      s.style.setProperty("--dx", (Math.random() * 60 - 30) + "px");
      s.style.setProperty("--r", (Math.random() * 720 - 360) + "deg");
      s.style.animationDelay = (Math.random() * 0.9) + "s";
      s.style.animationDuration = (1.6 + Math.random() * 1.2) + "s";
      host.appendChild(s);
    }
    document.body.appendChild(host);
    setTimeout(function () { host.remove(); }, 3400);
  }
  window.SaphiConfetti = confetti;
  document.addEventListener("DOMContentLoaded", function () {
    if (document.querySelector(".unlock-note")) confetti();
  });

  /* --- Entrance stagger: rows rise in once, then later rows don't --- */

  document.addEventListener("DOMContentLoaded", function () {
    var view = document.querySelector(".view.enter");
    if (view) setTimeout(function () { view.classList.remove("enter"); }, 700);
  });

  /* --- Compact appbar ------------------------------------------------- */
  // The page title stays in flow; past 24 px of scroll a glass mini bar
  // with the small title slides down. Passive, rAF-throttled listener.

  document.addEventListener("DOMContentLoaded", function () {
    var bar = document.querySelector(".appbar");
    var h1 = bar && bar.querySelector("h1");
    if (!h1) return;
    var mini = document.createElement("div");
    mini.className = "mini-bar";
    mini.setAttribute("aria-hidden", "true");
    var b = document.createElement("b");
    b.textContent = h1.textContent.trim();
    mini.appendChild(b);
    var sub = bar.querySelector(".chip-btn span");
    if (sub) {
      var sp = document.createElement("span");
      sp.textContent = "· " + sub.textContent.trim();
      mini.appendChild(sp);
    }
    mini.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
    });
    document.body.appendChild(mini);
    var ticking = false;
    function onScroll() {
      var on = window.scrollY > 24 + bar.offsetHeight;
      mini.classList.toggle("show", on);
      bar.classList.toggle("stuck", on);
      ticking = false;
    }
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
    }, { passive: true });
    onScroll();
  });

  /* --- Theme toggle (S5) ---------------------------------------------- */
  // Perfil > Apariencia: flips data-mode live (body/glass ease over .6 s)
  // and stores the choice under the same key base.html reads pre-paint.

  document.addEventListener("DOMContentLoaded", function () {
    var box = document.getElementById("theme-setting");
    if (!box) return;
    var root = document.documentElement;
    function sync() {
      box.querySelectorAll("[data-mode-set]").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.dataset.modeSet === root.dataset.mode));
      });
    }
    box.hidden = false;
    sync();
    box.addEventListener("click", function (e) {
      var b = e.target.closest("[data-mode-set]");
      if (!b) return;
      root.dataset.mode = b.dataset.modeSet;
      try { localStorage.setItem("saphi-mode", b.dataset.modeSet); } catch (err) { /* private mode: this page only */ }
      sync();
    });
  });

  /* --- Inline form check (S1) ----------------------------------------- */
  // Forms marked data-validate check their [data-msg] inputs before they
  // leave the page: the message lands under the field (warn-tinted), the
  // first bad field takes focus. The server re-checks and re-renders the
  // same markup, so the no-JS path looks identical. Delegated on document
  // so JS-rendered forms (the sandbox Detalles sheet) get it too.

  var MSG_NUMBER = "Escribí un número, por ejemplo 3,5.";

  function fieldError(inp, msg) {
    var field = inp.closest(".field");
    var err = document.getElementById(inp.id + "-err");
    if (field) field.classList.toggle("invalid", !!msg);
    if (msg) {
      inp.setAttribute("aria-invalid", "true");
      if (err) inp.setAttribute("aria-describedby", err.id);
    } else {
      inp.removeAttribute("aria-invalid");
      inp.removeAttribute("aria-describedby");
    }
    if (err) { err.textContent = msg || ""; err.hidden = !msg; }
  }
  window.SaphiFieldError = fieldError;

  function fieldCheck(inp) {
    var v = inp.value.trim();
    var msg = "";
    if (!v) {
      if (inp.required) msg = inp.dataset.msg;
    } else if (inp.dataset.min != null) {
      var n = Number(v.replace(",", "."));
      if (!isFinite(n) || (inp.hasAttribute("data-int") && !/^\d+$/.test(v))) msg = MSG_NUMBER;
      else if (n < +inp.dataset.min || n > +inp.dataset.max) msg = inp.dataset.msg;
    }
    fieldError(inp, msg);
    return !msg;
  }

  function nudge(el) {
    if (reduced || !el) return;
    el.classList.remove("nudge");
    void el.offsetWidth; // restart the one-shot shake
    el.classList.add("nudge");
  }

  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (!form.matches || !form.matches("form[data-validate]")) return;
    var first = null;
    form.querySelectorAll("[data-msg]").forEach(function (inp) {
      if (!fieldCheck(inp) && !first) first = inp;
    });
    if (!first) return;
    e.preventDefault();
    var box = first.closest("details");
    if (box) box.open = true;
    first.focus();
    nudge(first.closest(".field"));
  });
  // Fixing a flagged field clears its message as you type; leaving a
  // filled field checks it right away.
  document.addEventListener("input", function (e) {
    var inp = e.target;
    if (inp.matches && inp.matches("form[data-validate] [data-msg]") && inp.getAttribute("aria-invalid")) fieldCheck(inp);
  });
  document.addEventListener("focusout", function (e) {
    var inp = e.target;
    if (inp.matches && inp.matches("form[data-validate] [data-msg]") && inp.value.trim()) fieldCheck(inp);
  });

  /* --- Tour: word-by-word blur-in, slide direction -------------------- */

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".guide h1").forEach(function (h) {
      if (h.querySelector(".w")) return;
      var text = h.textContent.trim();
      h.setAttribute("aria-label", text);
      var wrap = document.createElement("span");
      wrap.setAttribute("aria-hidden", "true");
      text.split(/\s+/).forEach(function (w, i) {
        var span = document.createElement("span");
        span.className = "w";
        span.style.setProperty("--i", i);
        span.textContent = w;
        if (i) wrap.appendChild(document.createTextNode(" "));
        wrap.appendChild(span);
      });
      h.textContent = "";
      h.appendChild(wrap);
    });
    // "Atrás" deals the previous card from the left; everything else
    // arrives from the right.
    var form = document.getElementById("step-form");
    var dir = null;
    try { dir = sessionStorage.getItem("saphi-guide-dir"); sessionStorage.removeItem("saphi-guide-dir"); } catch (e) { /* storage unavailable */ }
    if (form && dir === "back") form.style.setProperty("--dx", "-24px");
    var back = document.querySelector(".guide-nav a.btn");
    if (back) {
      back.addEventListener("click", function () {
        try { sessionStorage.setItem("saphi-guide-dir", "back"); } catch (e) { /* storage unavailable */ }
      });
    }
  });
})();
