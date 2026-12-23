/* Install prompt: after the moment of value — the first space created
   or the first care task done — offer installing the app, once.

   Timing rules:
   - Reaching a sandbox (/espacios/<id>/) proves a space exists; a
     successful task-done request (POST /espacios/tareas/<key>/hecha/)
     proves the first completed task. Both stamp the flag and leave:
     the card never interrupts the moment itself — it can appear on a
     later page.
   - It shows once ever (SEEN_KEY), not on every page.
   - Never shows on /entrar/ (login or code screen) or when already
     installed (standalone display mode).
   - localStorage access is wrapped because private-mode Safari throws.
   - iOS has no beforeinstallprompt: Safari gets the Share → "Agregar a
     pantalla de inicio" hint instead of the install button.

   `?install-demo` in the URL forces the card for screenshots/QA. */
(function () {
  "use strict";

  var FLAG_KEY = "saphi-moment";
  var SEEN_KEY = "saphi-install-seen";

  // Landing download buttons ([data-install-app]) ask right away — no
  // moment-of-value gate: the reader came to download. They fire the
  // captured beforeinstallprompt; when the browser has not offered one
  // (dismissed before, not Chrome, already installed…) they open the
  // two-step "Agregar a pantalla de inicio" sheet (#install-help).
  var appBtns = document.querySelectorAll("[data-install-app]");
  if (appBtns.length) {
    var landingPrompt = null;
    var help = document.getElementById("install-help");
    var done = document.querySelector("[data-install-done]");
    var opener = null;
    var markDone = function () {
      if (done) done.hidden = false;
    };
    var closeHelp = function () {
      if (!help || help.hidden) return;
      help.hidden = true;
      if (opener) opener.focus();
    };
    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      landingPrompt = event;
    });
    window.addEventListener("appinstalled", markDone);
    if (window.matchMedia && matchMedia("(display-mode: standalone)").matches) {
      markDone();
    }
    appBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (landingPrompt) {
          landingPrompt.prompt();
          landingPrompt.userChoice.then(function (choice) {
            landingPrompt = null;
            if (choice && choice.outcome === "accepted") markDone();
          });
          return;
        }
        if (!help) return;
        opener = btn;
        help.hidden = false;
        var close = help.querySelector("[data-install-close]");
        if (close) close.focus();
      });
    });
    if (help) {
      var close = help.querySelector("[data-install-close]");
      if (close) close.addEventListener("click", closeHelp);
      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") closeHelp();
      });
    }
  }

  // Computers get no card: the side panel shows a "Descargar" button for as
  // long as the browser can install the app, on every page.
  if (window.matchMedia && matchMedia("(width >= 900px) and (hover: hover)").matches) {
    var side = document.querySelector("[data-install-side]");
    if (!side) return;
    var offer = null;
    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      offer = event;
      side.hidden = false;
    });
    window.addEventListener("appinstalled", function () { side.hidden = true; });
    side.addEventListener("click", function () {
      if (!offer) return;
      offer.prompt(); // one use only: the browser sends a new event after a "no"
      offer.userChoice.then(function () {
        offer = null;
        side.hidden = true;
      });
    });
    return;
  }

  var root = document.getElementById("install-prompt");
  if (!root) return;

  var store = {
    get: function (key) {
      try {
        return localStorage.getItem(key);
      } catch (e) {
        return null;
      }
    },
    set: function (key, value) {
      try {
        localStorage.setItem(key, value);
      } catch (e) {
        /* storage unavailable — the prompt just won't remember */
      }
    },
  };

  // A sandbox URL means the space was already created — stamp the moment
  // of value and leave: never interrupt the first sandbox visit itself.
  if (/^\/espacios\/\d+\//.test(location.pathname)) {
    store.set(FLAG_KEY, "1");
    return;
  }

  // A completed care task is the other moment of value: stamp it and let
  // the card appear on a later page, not mid-swap on Inicio.
  document.body.addEventListener("htmx:afterRequest", function (event) {
    var path =
      (event.detail.requestConfig && event.detail.requestConfig.path) || "";
    if (
      event.detail.successful !== false &&
      /^\/espacios\/tareas\/.+\/hecha\//.test(path)
    ) {
      store.set(FLAG_KEY, "1");
    }
  });

  if (/^\/entrar\//.test(location.pathname)) return; // login + code screen

  var demo = /[?&]install-demo/.test(location.search);
  if (!demo && !store.get(FLAG_KEY)) return; // no moment of value yet
  if (!demo && store.get(SEEN_KEY)) return; // shown once already

  var standalone =
    navigator.standalone === true ||
    (window.matchMedia && matchMedia("(display-mode: standalone)").matches);
  if (standalone) return;

  var ua = navigator.userAgent;
  var isIOS =
    /iP(hone|ad|od)/.test(ua) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var isIOSSafari =
    isIOS && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua);

  function show() {
    root.hidden = false;
    store.set(SEEN_KEY, "1"); // one-time nudge: never queue a second show
  }

  function hide() {
    root.hidden = true;
  }

  var deferred = null;

  if (isIOSSafari || (demo && isIOS)) {
    var iosNote = root.querySelector("[data-ip-ios]");
    var nativeNote = root.querySelector("[data-ip-native]");
    var cta = root.querySelector("[data-ip-install]");
    if (iosNote) iosNote.hidden = false;
    if (nativeNote) nativeNote.hidden = true;
    if (cta) cta.hidden = true;
    show();
  } else {
    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      deferred = event;
      show();
    });
    window.addEventListener("appinstalled", hide);
    if (demo) show(); // preview hook for screenshots/QA
  }

  var installBtn = root.querySelector("[data-ip-install]");
  if (installBtn) {
    installBtn.addEventListener("click", function () {
      if (!deferred) return;
      deferred.prompt();
      deferred.userChoice.then(function () {
        deferred = null;
        hide();
      });
    });
  }

  var closeBtn = root.querySelector("[data-ip-dismiss]");
  if (closeBtn) closeBtn.addEventListener("click", hide);
})();
