"""Postal image: 1080×1350 server-rendered SVG + PNG, cached by version."""

import io
import xml.etree.ElementTree as ET

import pytest
from django.urls import reverse
from django.utils import timezone
from PIL import Image as PILImage

from apps.catalog.models import Plant
from apps.share.models import ShareLink
from apps.share.rasterpng import svg_to_png
from apps.spaces.models import Placement
from apps.waitlist.models import Nursery, Signup

pytestmark = pytest.mark.django_db


@pytest.fixture
def planted(space):
    for slug, x, y in (
        ("lavanda", 100, 120),
        ("romero", 260, 300),
        ("hortensia", 320, 500),
        ("agapanto", 90, 250),
        ("salvia-mexicana", 285, 295),
        ("menta", 320, 400),
        ("flechilla", 120, 470),
        ("flechilla", 190, 500),
        ("lavanda", 270, 525),
        ("hortensia", 60, 60),
    ):
        Placement.objects.create(space=space, plant=Plant.objects.get(slug=slug), x_cm=x, y_cm=y)
    return space


def postal_url(link, fmt):
    return reverse(f"share-postal-{fmt}", args=[link.token])


class TestPostalSvg:
    def test_downloads_well_formed_svg(self, client, share_link, planted):
        res = client.get(postal_url(share_link, "svg"))
        assert res.status_code == 200
        assert res["Content-Type"].startswith("image/svg+xml")
        assert "attachment" in res["Content-Disposition"]
        assert res["X-Robots-Tag"] == "noindex"
        root = ET.fromstring(res.content)
        assert root.get("viewBox") == "0 0 1080 1350"

    def test_within_size_budget(self, client, share_link, planted):
        res = client.get(postal_url(share_link, "svg"))
        assert len(res.content) < 400_000

    def test_content(self, client, share_link, planted):
        body = client.get(postal_url(share_link, "svg")).content.decode()
        assert "Mi patio" in body  # title
        assert "Hecho con Saphi" in body and "saphi.app" in body  # footer
        assert "Lavanda" in body  # plant labels
        assert "Tierra libre" in body

    def test_at_most_8_labels(self, client, share_link, planted):
        body = client.get(postal_url(share_link, "svg")).content.decode()
        assert body.count('class="pl-lbl"') <= 8

    def test_nursery_credit_when_from_qr(self, client, user, space, planted):
        nursery = Nursery.objects.create(name="Vivero La Abeja", slug="abeja", zone="maipu")
        Signup.objects.create(
            name="Ana",
            email=user.email,
            zone="maipu",
            space_type="patio",
            source="qr",
            nursery=nursery,
            consent_at=timezone.now(),
        )
        link = ShareLink.issue(space)
        body = client.get(postal_url(link, "svg")).content.decode()
        assert "Plantas de Vivero La Abeja" in body

    def test_no_email_in_svg(self, client, user, share_link, planted):
        body = client.get(postal_url(share_link, "svg")).content.decode()
        assert user.email not in body

    def test_revoked_404(self, client, share_link):
        share_link.delete()
        assert client.get(postal_url(share_link, "svg")).status_code == 404


class TestPostalPng:
    def test_downloads_png(self, client, share_link, planted):
        from PIL import Image

        res = client.get(postal_url(share_link, "png"))
        assert res.status_code == 200
        assert res["Content-Type"] == "image/png"
        assert "attachment" in res["Content-Disposition"]
        img = Image.open(io.BytesIO(res.content))
        assert (img.width, img.height) == (1080, 1350)

    def test_png_has_content(self, client, share_link, planted):
        """Not a blank canvas: the bed, plants and text leave real ink."""
        from PIL import Image

        res = client.get(postal_url(share_link, "png"))
        img = Image.open(io.BytesIO(res.content)).convert("RGB")
        colors = img.getcolors(maxcolors=10_000_000)
        assert len(colors) > 200

    def test_revoked_404(self, client, share_link):
        share_link.delete()
        assert client.get(postal_url(share_link, "png")).status_code == 404


class TestPostalCache:
    def test_cached_output_changes_with_space_version(self, client, share_link, planted):
        first = client.get(postal_url(share_link, "svg")).content
        second = client.get(postal_url(share_link, "svg")).content
        assert first == second  # cached

        Placement.objects.create(
            space=planted,
            plant=Plant.objects.get(slug="menta"),
            x_cm=60,
            y_cm=560,
        )
        planted.save()  # bump updated_at
        third = client.get(postal_url(share_link, "svg")).content
        assert third != first


def test_png_draws_the_dots_a_canopy_is_made_of():
    dot = '<path d="M5 5l0 0" stroke="#224327" stroke-width="8" fill="none"/>'
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" width="10" height="10">'
    with PILImage.open(io.BytesIO(svg_to_png(f"{head}{dot}</svg>"))) as img:
        assert img.convert("RGB").getpixel((5, 3)) == (0x22, 0x43, 0x27)
