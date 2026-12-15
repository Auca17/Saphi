"""Content-Security-Policy on HTML, with a per-request script nonce."""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db

ROOT = Path(__file__).resolve().parents[3]
TEMPLATES = ROOT / "templates"
INLINE_SCRIPT = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)


def _nonce(header: str) -> str:
    match = re.search(r"'nonce-([^']+)'", header)
    assert match, header
    return match.group(1)


def test_html_response_carries_a_csp_nonce(client):
    response = client.get("/")
    header = response["Content-Security-Policy"]
    nonce = _nonce(header)
    assert "default-src 'self'" in header
    assert f'nonce="{nonce}"' in response.content.decode()


def test_header_nonce_matches_every_inline_script(client):
    response = client.get("/")
    nonce = _nonce(response["Content-Security-Policy"])
    html = response.content.decode()
    tags = INLINE_SCRIPT.findall(html)
    inline = [attrs for attrs in tags if "src=" not in attrs]
    assert inline, "landing should render at least one inline script"
    assert all(f'nonce="{nonce}"' in attrs for attrs in inline)


def test_each_request_gets_its_own_nonce(client):
    first = _nonce(client.get("/")["Content-Security-Policy"])
    second = _nonce(client.get("/")["Content-Security-Policy"])
    assert first != second


def test_non_html_responses_have_no_csp(client, django_user_model):
    assert "Content-Security-Policy" not in client.get("/sw.js")
    user = django_user_model.objects.create_user("csp@example.com")
    client.force_login(user)
    json_response = client.post("/guia/vista/")
    assert json_response["Content-Type"].startswith("application/json")
    assert "Content-Security-Policy" not in json_response


def test_templates_nonce_every_inline_script():
    offenders = []
    for path in TEMPLATES.rglob("*"):
        if path.suffix not in {".html", ".js"}:
            continue
        text = path.read_text(encoding="utf-8")
        for attrs in INLINE_SCRIPT.findall(text):
            if "src=" in attrs:
                continue
            if "nonce=" not in attrs:
                offenders.append(f"{path.relative_to(ROOT)}: <script{attrs}>")
    assert offenders == []


INLINE_HANDLER = re.compile(r"\son[a-z]+\s*=", re.IGNORECASE)


def test_templates_have_no_inline_event_handlers():
    """script-src with a nonce blocks onclick="..." attributes."""
    offenders = [
        str(path.relative_to(ROOT))
        for path in TEMPLATES.rglob("*.html")
        if INLINE_HANDLER.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_htmx_swapped_scripts_get_the_page_nonce(client):
    """A fragment swapped in by HTMX carries its own request's nonce; htmx must
    re-stamp it with the page nonce or the browser blocks it (signup form)."""
    response = client.get("/")
    nonce = _nonce(response["Content-Security-Policy"])
    html = response.content.decode()
    match = re.search(r'<meta name="htmx-config" content="([^"]*)"', html)
    assert match, "base.html should configure htmx"
    assert f"&quot;inlineScriptNonce&quot;: &quot;{nonce}&quot;" in match.group(1)
