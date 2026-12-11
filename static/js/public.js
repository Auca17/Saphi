/* Public pages: small progressive enhancements. Loaded only by public
   templates (catalog, glossary, share) — the logged-in shell is untouched.
   Every behavior degrades silently without JS or on old browsers. */
"use strict";

/* HTMX swaps replace only the result list: dim the old results while the
   request is in flight and resync the filter control's aria-current so
   the sliding pill lands on the pill the user actually picked. */
(function () {
  function loading(target, on) {
    if (target && target.classList) target.classList.toggle("is-loading", on);
  }
  function resyncSeg(path) {
    var seg = document.querySelector(".seg");
    if (!seg) return;
    var kind = new URLSearchParams((path.split("?")[1] || "")).get("kind") || "";
    seg.querySelectorAll("a").forEach(function (a) {
      var aKind =
        new URLSearchParams((a.getAttribute("href") || "").split("?")[1] || "").get(
          "kind",
        ) || "";
      a.setAttribute("aria-current", aKind === kind ? "true" : "false");
    });
  }
  /* Same staleness for the glossary's category chips (param "cat"). */
  function resyncChips(path) {
    var chips = document.querySelectorAll(".letters .chip[aria-current]");
    if (!chips.length) return;
    var cat = new URLSearchParams((path.split("?")[1] || "")).get("cat") || "";
    chips.forEach(function (a) {
      var aCat =
        new URLSearchParams((a.getAttribute("href") || "").split("?")[1] || "").get(
          "cat",
        ) || "";
      var on = aCat === cat;
      a.setAttribute("aria-current", on ? "true" : "false");
      a.classList.toggle("on", on);
    });
  }
  document.body.addEventListener("htmx:beforeRequest", function (e) {
    loading(e.detail.target, true);
  });
  document.body.addEventListener("htmx:afterRequest", function (e) {
    loading(e.detail.target, false);
  });
  document.body.addEventListener("htmx:afterSwap", function (e) {
    var t = e.detail.target;
    loading(t, false);
    var path = (e.detail.requestConfig && e.detail.requestConfig.path) || "";
    if (t && (t.id === "catalogo-lista" || t.id === "glosario-lista")) {
      resyncSeg(path);
      resyncChips(path);
    }
  });
})();

/* Glossary links ("a.gloss", dotted underline): a tooltip-like popover
   shows the term's short definition. It appears on hover and keyboard
   focus; on touch the first tap previews and the second navigates.
   Definitions are fetched once per term from the term page itself. */
(function () {
  var defs = new Map();
  var tip = null;
  var tipFor = null;
  var coarse = window.matchMedia("(pointer: coarse)");

  function hide() {
    if (tip) tip.remove();
    tip = null;
    tipFor = null;
  }

  function place(a) {
    var r = a.getBoundingClientRect();
    var x = Math.min(
      Math.max(8, r.left + r.width / 2 - tip.offsetWidth / 2),
      document.documentElement.clientWidth - tip.offsetWidth - 8,
    );
    var y = r.top + window.scrollY - tip.offsetHeight - 8;
    if (r.top - tip.offsetHeight - 8 < 0) y = r.bottom + window.scrollY + 8;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }

  function show(a) {
    if (tipFor === a && tip) return;
    hide();
    tipFor = a;
    var slug = (a.getAttribute("href") || "").split("/").filter(Boolean).pop();
    tip = document.createElement("div");
    tip.className = "gloss-tip";
    tip.id = "gloss-tip";
    tip.setAttribute("role", "tooltip");
    tip.textContent = a.textContent + "…";
    document.body.appendChild(tip);
    a.setAttribute("aria-describedby", "gloss-tip");
    place(a);
    if (!defs.has(slug)) {
      defs.set(slug, null);
      fetch("/glosario/" + slug + "/", { credentials: "same-origin" })
        .then(function (r) {
          return r.text();
        })
        .then(function (html) {
          var doc = new DOMParser().parseFromString(html, "text/html");
          var def = doc.querySelector("[data-gloss-def]");
          defs.set(slug, def ? def.getAttribute("data-gloss-def") : "");
        })
        .then(function () {
          if (tipFor === a && tip) {
            var d = defs.get(slug);
            if (d) tip.textContent = d;
            place(a);
          }
        })
        .catch(function () {});
    } else if (defs.get(slug)) {
      tip.textContent = defs.get(slug);
      place(a);
    }
  }

  document.addEventListener("pointerover", function (e) {
    var a = e.target.closest && e.target.closest("a.gloss");
    if (a) show(a);
  });
  document.addEventListener("pointerout", function (e) {
    if (tipFor && e.target === tipFor && e.pointerType === "mouse") hide();
  });
  document.addEventListener("focusin", function (e) {
    var a = e.target.closest && e.target.closest("a.gloss");
    if (a) show(a);
  });
  document.addEventListener("focusout", function (e) {
    if (tipFor && e.target === tipFor) hide();
  });
  /* Touch: first tap shows the tip, second tap follows the link. */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a.gloss");
    if (a && coarse.matches && tipFor !== a) {
      e.preventDefault();
      show(a);
      return;
    }
    if (!a && tip) hide();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && tip) {
      hide();
      if (tipFor) tipFor.focus();
    }
  });
  window.addEventListener("scroll", hide, { passive: true });
})();
