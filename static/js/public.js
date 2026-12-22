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
    var held = document.getElementById("cat-kind");
    // the search form's own request carries no kind in its path: keep it
    if (!seg || (held && path.indexOf("kind=") < 0)) return;
    var kind = new URLSearchParams((path.split("?")[1] || "")).get("kind") || "";
    if (held) held.value = kind;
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

/* Landing story (templates/waitlist/landing.html). Never scroll-jacks:
   it only reads the scroll position.
   1. Roots: where CSS scroll timelines are missing, draw each stroke as
      the reading line (78% down the viewport) crosses its --y0..--y1
      window. rAF-throttled, and only while the soil is on screen.
   2. The hero patio's wind pauses off screen.
   3. Mocks below the fold wait (.lv-wait) and tell their before/after
      once when they scroll in. Reduced motion: none of the motion. */
(function () {
  var box = document.querySelector("[data-lv-roots]");
  if (!box || !("IntersectionObserver" in window)) return;
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.querySelectorAll("[data-lv-wind]").forEach(function (el) {
    new IntersectionObserver(function (es) {
      el.classList.toggle("is-off", !es[0].isIntersecting);
    }).observe(el);
  });
  if (still) return;

  var reveal = new IntersectionObserver(
    function (es, obs) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.remove("lv-wait");
        obs.unobserve(e.target);
      });
    },
    { threshold: 0.45 },
  );
  document.querySelectorAll("[data-lv-reveal]").forEach(function (el) {
    if (el.getBoundingClientRect().top < window.innerHeight) return;
    el.classList.add("lv-wait");
    reveal.observe(el);
  });

  if (window.CSS && CSS.supports("animation-timeline: view()")) return;
  /* two layouts (narrow / wide); measure whichever one CSS shows */
  var arts = [].slice.call(box.querySelectorAll("svg"));
  var parts = arts.map(function (svg) {
    return [].map.call(svg.querySelectorAll("[style*='--y0']"), function (el) {
      return {
        el: el,
        path: el.tagName.toLowerCase() === "path",
        y0: parseFloat(el.style.getPropertyValue("--y0")),
        y1: parseFloat(el.style.getPropertyValue("--y1")),
      };
    });
  });
  var visible = false;
  var queued = false;
  function draw() {
    queued = false;
    var i = arts.findIndex(function (svg) {
      return svg.getBoundingClientRect().width > 0;
    });
    if (i < 0) return;
    var r = arts[i].getBoundingClientRect();
    var line = ((window.innerHeight * 0.78 - r.top) * arts[i].viewBox.baseVal.width) / r.width;
    parts[i].forEach(function (p) {
      var k = Math.min(1, Math.max(0, (line - p.y0) / (p.y1 - p.y0)));
      if (p.path) p.el.style.strokeDashoffset = String(1 - k);
      else p.el.style.opacity = String(k);
    });
  }
  function schedule() {
    if (visible && !queued) {
      queued = true;
      window.requestAnimationFrame(draw);
    }
  }
  draw();
  new IntersectionObserver(function (es) {
    visible = es[0].isIntersecting;
    schedule();
  }).observe(box);
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule, { passive: true });
})();

/* Landing extras: iPadOS reports a Mac User-Agent, so the server shows the
   desktop button; touch + MacIntel means iPad -> the iPhone variant.
   "Más plantas" drifts slowly: the items are cloned once (hidden from
   assistive tech) so the loop is seamless; it pauses on hover, focus and
   touch (CSS), and stays a plain swipeable row under reduced motion. */
(function () {
  var page = document.querySelector(".lv-page");
  if (!page) return;
  if (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1) {
    page.dataset.platform = "ios";
  }
  var view = document.querySelector("[data-lv-band]");
  if (!view || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  var track = view.firstElementChild;
  var n = track.children.length;
  for (var i = 0; i < n; i++) {
    var c = track.children[i].cloneNode(true);
    c.setAttribute("aria-hidden", "true");
    track.appendChild(c);
  }
  view.style.setProperty("--lv-drift", n * 5 + "s");
  view.classList.add("is-drifting");
  var t = 0;
  view.addEventListener("pointerdown", function () {
    clearTimeout(t);
    view.classList.add("is-held");
  });
  view.addEventListener("pointerup", function () {
    t = setTimeout(function () {
      view.classList.remove("is-held");
    }, 2500);
  });
})();

/* The iOS waitlist sits in a <details>: whatever the form answers
   (errors or the success state), keep it visible. */
document.body.addEventListener("htmx:afterSwap", function () {
  var d = document.querySelector("details.lv-notify");
  if (d && d.querySelector("#signup-box")) d.open = true;
});
