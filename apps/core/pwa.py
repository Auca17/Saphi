"""PWA support: the service worker's cache version and shell asset list.

The SW precaches the pages and static assets below. Its cache name carries
``sw_version()`` so a deploy that changes any static file installs a fresh
cache instead of serving a stale mix.
"""

import hashlib
from pathlib import Path

from django.contrib.staticfiles import finders
from django.templatetags.static import static

# Static files that must work without any signal (app shell + sandbox).
SHELL_STATIC = (
    "css/tokens.css",
    "css/fonts.css",
    "css/app.css",
    "css/sandbox.css",
    "css/sections.css",
    "backdrop/leaves.webp",
    "vendor/htmx.min.js",
    "js/sandbox.js",
    "css/catalog.css",
    "css/public.css",
    "css/onboarding.css",
    "js/app.js",
    "js/catalog.js",
    "js/tour.js",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "icons/icon-maskable-512.png",
    "icons/icon-monochrome-512.png",
    "icons/apple-touch-icon-180.png",
)

# Manifest shortcut targets: warmed at install time, but only when the
# response is the real page — a redirect (to /entrar/) is skipped so a
# login page can never be served from cache as an app screen.
SHORTCUT_URLS = ("/inicio/", "/jardin/", "/cosecha/")


def sw_version() -> str:
    """Short token for the SW cache name, tied to the staticfiles manifest.

    Hashed static URLs (CompressedManifestStaticFilesStorage) already change
    whenever an asset changes; file contents are mixed in too so edits bump
    the version while running un-hashed in development.
    """
    digest = hashlib.sha256()
    for name in SHELL_STATIC:
        digest.update(static(name).encode())
        path = finders.find(name)
        if path:
            digest.update(Path(path).read_bytes())
    return digest.hexdigest()[:12]
