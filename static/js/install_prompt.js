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
