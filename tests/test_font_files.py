"""Font payload pins (S6): every font byte is downloaded once.

Figtree and Bricolage Grotesque are variable fonts — one file already
holds every weight. Shipping a byte-identical copy per weight made the
browser download the same font under two or three URLs (the landing paid
three Figtree copies, about 41 KB on mobile data).
"""

import hashlib
import re
from pathlib import Path

import pytest
from django.conf import settings

FONTS = Path(settings.BASE_DIR) / "static" / "fonts"
FONTS_CSS = Path(settings.BASE_DIR) / "static" / "css" / "fonts.css"


def test_no_two_font_files_share_bytes():
    seen = {}
    for path in sorted(FONTS.glob("*.woff2")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest not in seen, f"{path.name} duplicates {seen[digest]}"
        seen[digest] = path.name


def test_every_font_face_points_at_an_existing_file():
    urls = re.findall(r"url\('\.\./fonts/([^']+)'\)", FONTS_CSS.read_text(encoding="utf-8"))
    assert urls
    for name in urls:
        assert (FONTS / name).is_file(), name


@pytest.mark.django_db
def test_preloads_are_distinct_existing_files(client):
    html = client.get("/").content.decode()
    preloads = re.findall(r'rel="preload" href="/static/fonts/([^"]+)"', html)
    assert preloads
    assert len(preloads) == len(set(preloads))
    for name in preloads:
        assert (FONTS / name).is_file(), name
