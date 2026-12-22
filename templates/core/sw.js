{% load static %}/* Saphi service worker: keeps the app usable with weak or no
   signal. Static assets with a content hash in their name are cache-first;
   the ones without it (development) are network-first, so two versions of
   the app can never be mixed; pages are network-first with a short timeout, falling back to
   the last cached copy and then to the friendly /offline/ page.
   Authenticated JSON is never cached, and logout/account deletion wipes
   every cache so one user's data can never reach the next on a shared
   phone. */
const VERSION = "{{ sw_version }}";
const CACHE = "saphi-" + VERSION;
const OFFLINE_URL = "/offline/";
const NAV_TIMEOUT_MS = 3000;
// Pages that are never kept for offline use: the full data export, account
// deletion, staff admin and the login flow (one-time codes).
const NEVER_CACHE_PREFIXES = ["/perfil/datos.json", "/perfil/borrar/", "/admin/", "/entrar/"];

const SHELL = [
  "/",
  OFFLINE_URL,
  "/catalogo/",
  "/glosario/",
  {% for name in shell_static %}"{% static name %}",{% endfor %}
];

// Manifest shortcut targets: warmed at install time when a session
// exists. redirect:"manual" yields an opaque-redirect response for the
// /entrar/ bounce, so anonymous installs never cache the login page
// under an app URL.
const SHORTCUT_URLS = [{% for url in shortcuts %}"{{ url }}",{% endfor %}];

// The browser's own HTTP cache may still hold the previous build's files:
// go to the network for every shell file, or a new worker would freeze the
// old ones under the new version.
const shellRequests = () => SHELL.map((url) => new Request(url, { cache: "reload" }));
const HASHED_STATIC = /\.[0-9a-f]{12}\.[a-z0-9]+$/;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) =>
      cache.addAll(shellRequests()).then(() =>
        Promise.all(
          SHORTCUT_URLS.map((url) =>
            fetch(url, { redirect: "manual" })
              .then((response) => (response.ok ? cache.put(url, response) : null))
              .catch(() => null)
          )
        )
      )
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))
      )
      .then(() => self.clients.claim())
  );
});

// Logout, account deletion and the login page post this; drop every cache
// so nothing from a session can leak to whoever uses the device next, then
// restore the public shell so the offline fallback keeps working.
self.addEventListener("message", (event) => {
  if (event.data === "CLEAR_CACHES") {
    event.waitUntil(
      caches
        .keys()
        .then((keys) => Promise.all(keys.map((key) => caches.delete(key))))
        .then(() => caches.open(CACHE))
        .then((cache) => cache.addAll(shellRequests()))
    );
  }
});

function cacheablePage(request, response) {
  if (!response.ok) return false;
  if ((response.headers.get("Cache-Control") || "").includes("no-store")) return false;
  const path = new URL(request.url).pathname;
  return !NEVER_CACHE_PREFIXES.some((prefix) => path.startsWith(prefix));
}

/* Pages: network first, but a patio signal is slow — after ~3 s fall back
   to the last cached copy of that page, else the friendly offline page. */
function networkFirstPage(request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), NAV_TIMEOUT_MS);
  return fetch(request, { signal: controller.signal })
    .then((response) => {
      clearTimeout(timer);
      if (cacheablePage(request, response)) {
        const copy = response.clone();
        caches.open(CACHE).then((cache) => cache.put(request, copy));
      }
      return response;
    })
    .catch(() => {
      clearTimeout(timer);
      return caches
        .match(request)
        .then((hit) => hit || caches.match(OFFLINE_URL));
    });
}

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;

  if (event.request.mode === "navigate") {
    event.respondWith(networkFirstPage(event.request));
    return;
  }

  // Only same-origin static assets go cache-first. API/JSON requests are
  // left alone: they carry per-user data and must never be replayed from
  // cache for someone else.
  const url = new URL(event.request.url);
  if (url.origin === location.origin && url.pathname.startsWith("/static/")) {
    const hashed = HASHED_STATIC.test(url.pathname);
    const fromNetwork = () =>
      fetch(event.request, hashed ? {} : { cache: "no-cache" }).then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE).then((cache) => cache.put(event.request, copy));
        }
        return response;
      });
    const fromCache = () => caches.match(event.request);
    event.respondWith(
      hashed
        ? fromCache().then((hit) => hit || fromNetwork())
        : fromNetwork().catch(() => fromCache().then((hit) => hit || Response.error()))
    );
  }
});
