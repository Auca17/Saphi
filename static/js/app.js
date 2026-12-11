/* Saphi app shell — small progressive-enhancement behaviors:
   - Hoy list: optimistic check draw, fold-to-tray on done, counter tick
   - Day sheet: bottom sheet with scrim, Esc and grab-handle drag-to-close
   - Login: per-digit code cells + success transition into the app
   - Logros: one-time leaf confetti on a fresh unlock
   Everything degrades to plain POST + full reload without JS. */
(function () {
  "use strict";

  var reduced = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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
    flying.set(form, { check: check, prev: prev });
  });
  function revertCheck(e) {
    var el = e.detail && e.detail.elt;
    if (!(el instanceof HTMLFormElement)) return;
    var st = flying.get(el);
    if (st) { st.check.setAttribute("aria-checked", st.prev || "false"); flying.delete(el); }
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
    if (newRow && newRow.classList.contains("task-done")) {
      collapseRow(row, function () {
        var list = doneList(true);
        if (list) list.prepend(newRow); else panel.appendChild(newRow);
        tickDone(1);
        tickHoy(1);
      });
    } else if (newRow) {
      collapseRow(row, function () {
        var stg = panel.querySelector(".stg");
        (stg || panel).appendChild(newRow);
        tickDone(-1);
        tickHoy(-1);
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
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeDaySheet();
    });

    var drag = null;
    daySheet.addEventListener("pointerdown", function (e) {
      if (!daySheet.classList.contains("open")) return;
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
})();
