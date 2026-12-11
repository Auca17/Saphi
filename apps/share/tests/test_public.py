"""Public share page /p/<token>/: read-only plan, noindex, no leaks."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.share import rate_limit
from apps.share.models import ShareLink
from apps.spaces.models import Placement, Space
from apps.waitlist.models import Signup

pytestmark = pytest.mark.django_db


@pytest.fixture
def planted(space):
    from apps.catalog.models import Plant

    for slug, x, y in (("lavanda", 100, 120), ("romero", 260, 300)):
        Placement.objects.create(space=space, plant=Plant.objects.get(slug=slug), x_cm=x, y_cm=y)
    return space


def public_url(link):
    return reverse("share-public", args=[link.token])


class TestPublicPage:
    def test_renders_plan_and_plant_list(self, client, share_link, planted):
        res = client.get(public_url(share_link))
        body = res.content.decode()
        assert res.status_code == 200
        assert "Mi patio" in body
        assert "<svg" in body  # the to-scale plan
        assert "Lavanda" in body and "Romero" in body
        assert "Tierra libre" in body  # free-soil metric
        assert "?ref=share" in body  # attributable CTA

    def test_anonymous_access(self, client, share_link):
        assert client.get(public_url(share_link)).status_code == 200

    def test_unknown_token_404(self, client):
        assert client.get(reverse("share-public", args=["nope123"])).status_code == 404

    def test_revoked_link_404(self, client, share_link):
        share_link.delete()
        assert client.get(public_url(share_link)).status_code == 404

    def test_noindex_meta_and_header(self, client, share_link):
        res = client.get(public_url(share_link))
        assert res["X-Robots-Tag"] == "noindex"
        assert 'name="robots" content="noindex"' in res.content.decode()

    def test_no_email_no_other_spaces_no_edit_endpoints(self, client, user, share_link, planted):
        Space.objects.create(user=user, name="Secreto", width_cm=100, length_cm=100)
        body = client.get(public_url(share_link)).content.decode()
        assert user.email not in body
        assert "Secreto" not in body
        assert "/api/espacios" not in body
        assert "editar" not in body.lower()

    def test_owner_name_hidden_by_default(self, client, user, share_link):
        Signup.objects.create(
            name="Ana García",
            email=user.email,
            zone="maipu",
            space_type="patio",
            source="direct",
            consent_at=timezone.now(),
        )
        body = client.get(public_url(share_link)).content.decode()
        assert "Ana" not in body

    def test_owner_name_when_opted_in(self, client, user, space):
        Signup.objects.create(
            name="Ana García",
            email=user.email,
            zone="maipu",
            space_type="patio",
            source="direct",
            consent_at=timezone.now(),
        )
        link = ShareLink.issue(space, show_name=True)
        body = client.get(reverse("share-public", args=[link.token])).content.decode()
        assert "Ana" in body
        assert "García" not in body  # first name only
        assert user.email not in body

    def test_lookup_rate_limit(self, client, share_link, monkeypatch):
        monkeypatch.setattr(rate_limit, "LOOKUP_LIMIT", 2)
        assert client.get(public_url(share_link)).status_code == 200
        assert client.get(public_url(share_link)).status_code == 200
        assert client.get(public_url(share_link)).status_code == 429

    def test_no_service_worker_or_manifest(self, client, share_link):
        """Public pages stay out of the PWA shell."""
        body = client.get(public_url(share_link)).content.decode()
        assert "sw.js" not in body
        assert "manifest.webmanifest" not in body
