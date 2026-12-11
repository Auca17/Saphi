"""User-controlled strings must never break out of SVG/HTML attributes.

Regression for a stored XSS: xml.sax.saxutils.escape does not escape double
quotes, so a space named `x" onload="alert(1)` injected an onload handler
into the inline plan SVG on the public page and into the postal SVG.
"""

import xml.etree.ElementTree as ET

import pytest

pytestmark = pytest.mark.django_db

EVIL = 'x" onload="alert(1)" y="'


def _handlers(root):
    return [
        (el.tag, attr) for el in root.iter() for attr in el.attrib if attr.lower().startswith("on")
    ]


def test_public_page_plan_has_no_injected_handler(client, space, share_link):
    space.name = EVIL
    space.save()
    html = client.get(share_link.get_absolute_url()).content.decode()
    assert 'onload="alert(1)"' not in html
    assert "&quot;" in html or "&#x27;" in html or "&#34;" in html


def test_postal_svg_has_no_injected_handler(client, space, share_link):
    space.name = EVIL
    space.save()
    url = share_link.get_absolute_url().rstrip("/") + "/postal.svg"
    body = client.get(url).content.decode()
    root = ET.fromstring(body)
    assert _handlers(root) == []


def test_postal_svg_survives_control_characters(client, space, share_link):
    space.name = "Patio\x01\x0b raro"
    space.save()
    url = share_link.get_absolute_url().rstrip("/") + "/postal.svg"
    res = client.get(url)
    assert res.status_code == 200
    ET.fromstring(res.content.decode())  # well-formed XML


def test_postal_svg_response_cannot_run_script(client, space, share_link):
    url = share_link.get_absolute_url().rstrip("/") + "/postal.svg"
    res = client.get(url)
    csp = res.headers.get("Content-Security-Policy", "")
    assert "script-src 'none'" in csp or "default-src 'none'" in csp


def test_show_name_string_false_is_false(auth, space):
    from django.urls import reverse

    url = reverse("api-share-create", args=[space.pk])
    auth.post(url, data='{"show_name": "false"}', content_type="application/json")
    space.share_link.refresh_from_db()
    assert space.share_link.show_name is False
