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
    "vendor/htmx.min.js",
    "js/sandbox.js",
    "js/catalog.js",
    "icons/icon-192.png",
    "icons/icon-512.png",
)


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
