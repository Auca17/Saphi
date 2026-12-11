{% load static %}/* Saphi service worker: keeps the app usable with weak or no
   signal. Static assets are cache-first under a version tied to the static
   manifest; pages are network-first with a short timeout, falling back to
   the last cached copy and then to the friendly /offline/ page.
   Authenticated JSON is never cached, and logout/account deletion wipes
   every cache so one user's data can never reach the next on a shared
   phone. */
const VERSION = "{{ sw_version }}";
const CACHE = "saphi-" + VERSION;
const OFFLINE_URL = "/offline/";
const NAV_TIMEOUT_MS = 3000;

const SHELL = [
  "/",
  OFFLINE_URL,
  "/catalogo/",
  "/glosario/",
  {% for name in shell_static %}"{% static name %}",{% endfor %}
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)));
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

// The logout and account-deletion pages post this; drop every cache so
// nothing from the session can leak to whoever uses the device next.
self.addEventListener("message", (event) => {
  if (event.data === "CLEAR_CACHES") {
    event.waitUntil(
      caches.keys().then((keys) => Promise.all(keys.map((key) => caches.delete(key))))
    );
  }
});

/* Pages: network first, but a patio signal is slow — after ~3 s fall back
   to the last cached copy of that page, else the friendly offline page. */
function networkFirstPage(request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), NAV_TIMEOUT_MS);
  return fetch(request, { signal: controller.signal })
    .then((response) => {
      clearTimeout(timer);
      if (response.ok) {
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
    event.respondWith(
      caches.match(event.request).then(
        (hit) =>
          hit ||
          fetch(event.request).then((response) => {
            if (response.ok) {
              const copy = response.clone();
              caches.open(CACHE).then((cache) => cache.put(event.request, copy));
            }
            return response;
          })
      )
    );
  }
});
