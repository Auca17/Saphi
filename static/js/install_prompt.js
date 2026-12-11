/* Install prompt: after the user has a space — the moment Saphi became
   theirs — offer installing the app, at most once every 30 days.

   Timing rules:
   - Reaching a sandbox (/espacios/<id>/) proves a space exists; the flag
     is written there and read on later pages, so the card can never
     appear on a first visit or while the space is being built.
   - Never shows when already installed (standalone display mode).
   - Dismissal is remembered for 30 days; localStorage access is wrapped
     because private-mode Safari throws on it.
   - iOS has no beforeinstallprompt: Safari gets the Share → "Agregar a
     pantalla de inicio" hint instead of the install button.

   `?install-demo` in the URL forces the card for screenshots/QA. */
(function () {
  "use strict";

  var FLAG_KEY = "saphi-has-space";
  var DISMISS_KEY = "saphi-install-dismissed";
  var DISMISS_MS = 30 * 24 * 60 * 60 * 1000; // 30 days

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

  var demo = /[?&]install-demo/.test(location.search);
  if (!demo && !store.get(FLAG_KEY)) return; // no space yet → never prompt

  var dismissedAt = Number(store.get(DISMISS_KEY) || 0);
  if (!demo && dismissedAt && Date.now() - dismissedAt < DISMISS_MS) return;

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
  }

  function hide() {
    root.hidden = true;
  }

  function dismiss() {
    store.set(DISMISS_KEY, String(Date.now()));
    hide();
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
  if (closeBtn) closeBtn.addEventListener("click", dismiss);
})();
