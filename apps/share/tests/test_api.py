"""Owner endpoints: create/revoke a share link for a space you own."""

import json

import pytest
from django.urls import reverse

from apps.share.models import ShareLink

pytestmark = pytest.mark.django_db


def create_url(space):
    return reverse("api-share-create", args=[space.pk])


def revoke_url(space):
    return reverse("api-share-revoke", args=[space.pk])


class TestCreate:
    def test_creates_link_and_returns_public_url(self, auth, space):
        res = auth.post(create_url(space), "{}", content_type="application/json")
        assert res.status_code == 200
        link = ShareLink.objects.get(space=space)
        assert res.json()["url"].endswith(f"/p/{link.token}/")
        assert res.json()["show_name"] is False

    def test_idempotent_keeps_token(self, auth, space, share_link):
        res = auth.post(create_url(space), "{}", content_type="application/json")
        assert res.json()["url"].endswith(f"/p/{share_link.token}/")
        assert ShareLink.objects.filter(space=space).count() == 1

    def test_show_name_opt_in(self, auth, space, share_link):
        res = auth.post(
            create_url(space),
            json.dumps({"show_name": True}),
            content_type="application/json",
        )
        assert res.json()["show_name"] is True
        share_link.refresh_from_db()
        assert share_link.show_name is True

    def test_other_user_gets_404(self, auth, other_user):
        foreign = other_user.spaces.create(name="Ajeno", width_cm=200, length_cm=200)
        res = auth.post(create_url(foreign), "{}", content_type="application/json")
        assert res.status_code == 404
        assert not ShareLink.objects.filter(space=foreign).exists()

    def test_anonymous_redirected(self, client, space):
        res = client.post(create_url(space), "{}", content_type="application/json")
        assert res.status_code == 302
        assert not ShareLink.objects.filter(space=space).exists()

    def test_get_not_allowed(self, auth, space):
        assert auth.get(create_url(space)).status_code == 405


class TestRevoke:
    def test_revoke_deletes_link_and_public_404s(self, auth, space, share_link):
        res = auth.post(revoke_url(space), "{}", content_type="application/json")
        assert res.status_code == 200
        assert not ShareLink.objects.filter(space=space).exists()
        public = reverse("share-public", args=[share_link.token])
        assert auth.get(public).status_code == 404

    def test_reshare_after_revoke_mints_new_token(self, auth, space, share_link):
        old = share_link.token
        auth.post(revoke_url(space), "{}", content_type="application/json")
        res = auth.post(create_url(space), "{}", content_type="application/json")
        assert old not in res.json()["url"]

    def test_other_user_cannot_revoke(self, auth, other_user, space, share_link):
        foreign = other_user.spaces.create(name="Ajeno", width_cm=200, length_cm=200)
        res = auth.post(revoke_url(foreign), "{}", content_type="application/json")
        assert res.status_code == 404
        assert ShareLink.objects.filter(space=space).exists()
