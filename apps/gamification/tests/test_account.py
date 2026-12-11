"""Account controls tests (M5): zone, data export and account deletion."""

import json
import logging

import pytest
from django.contrib.sessions.models import Session
from django.test import Client
from django.utils import timezone

from apps.accounts.models import EmailLoginCode, RateLimitCounter
from apps.accounts.rate_limit import _digest, normalize_email
from apps.gamification.models import AchievementUnlock
from apps.gamification.services import export_data
from apps.spaces.models import CareTaskState, HarvestEntry, IssueSighting, Placement, Space
from apps.waitlist.models import Signup
from apps.weather.models import PrecautionDone

from .conftest import mk_plant, mk_space

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, user):
    client.force_login(user)
    return client


def mk_signup(email, **kw):
    return Signup.objects.create(
        name="Ana",
        email=email,
        zone="maipu",
        space_type="patio",
        source="direct",
        consent_at=timezone.now(),
        **kw,
    )


class TestExport:
    def test_requires_login(self, client):
        response = client.get("/perfil/datos.json")
        assert response.status_code == 302

    def test_downloads_json_attachment(self, logged_client):
        response = logged_client.get("/perfil/datos.json")
        assert response.status_code == 200
        assert "attachment" in response["Content-Disposition"]
        assert "saphi" in response["Content-Disposition"]
        data = json.loads(response.content)
        assert data["profile"]["email"] == "jardinera@example.com"

    def test_contains_only_own_data(self, user, other_user):
        space = mk_space(user, name="Mi patio")
        mk_plant(space, "lavanda", planted_at=timezone.localdate())
        mk_plant(mk_space(other_user, name="Ajeno"), "tomate")

        data = export_data(user)
        blob = json.dumps(data, ensure_ascii=False)
        assert "Mi patio" in blob
        assert "Lavanda" in blob
        assert "Ajeno" not in blob
        assert "otra@example.com" not in blob
        placement = data["spaces"][0]["placements"][0]
        assert placement["scientific_name"] == "Lavandula angustifolia"
        assert placement["planted_at"] is not None

    def test_never_cached(self, logged_client):
        """V2: the export holds personal data — never let it be cached."""
        response = logged_client.get("/perfil/datos.json")
        assert "no-store" in response["Cache-Control"]
        assert "private" in response["Cache-Control"]

    def test_lists_active_share_links(self, user):
        """Share links are part of the user's data: active ones are listed."""
        from apps.share.models import ShareLink

        space = mk_space(user, name="Mi patio")
        other_space = mk_space(user, name="Sin link")
        link = ShareLink.issue(space, show_name=True)

        data = export_data(user)
        assert data["share_links"] == [
            {
                "space": "Mi patio",
                "url_path": link.get_absolute_url(),
                "show_name": True,
                "created_at": link.created_at.isoformat(),
            }
        ]
        assert other_space.name not in [link_["space"] for link_ in data["share_links"]]

    def test_revoked_links_are_not_listed(self, user):
        from apps.share.models import ShareLink

        link = ShareLink.issue(mk_space(user))
        link.delete()
        assert export_data(user)["share_links"] == []

    def test_includes_precautions_and_unlocks(self, user):
        """V3: the delete screen lists logros y avisos, so the export must
        contain them too."""
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-10")
        AchievementUnlock.objects.create(user=user, chain="coleccionista", tier=1)

        data = export_data(user)
        assert data["precautions_done"] == [
            {"key": "granizo-2026-12-10", "done_at": data["precautions_done"][0]["done_at"]}
        ]
        assert data["achievement_unlocks"] == [
            {
                "chain": "coleccionista",
                "tier": 1,
                "earned_at": data["achievement_unlocks"][0]["earned_at"],
            }
        ]

    def test_includes_harvests(self, user):
        """The harvest log is user data — it belongs in the export."""
        space = mk_space(user, kind=Space.Kind.HARVEST, name="Huerta")
        pl = mk_plant(space, "tomate", planted_at=timezone.localdate())
        HarvestEntry.objects.create(
            placement=pl,
            date=timezone.localdate(),
            amount=2.5,
            unit="kg",
            note="Para salsa",
        )
        data = export_data(user)
        assert data["spaces"][0]["placements"][0]["harvests"] == [
            {
                "date": str(timezone.localdate()),
                "amount": 2.5,
                "unit": "kg",
                "note": "Para salsa",
            }
        ]

    def test_harvest_scoping_in_export(self, user, other_user):
        foreign = mk_space(other_user, kind=Space.Kind.HARVEST, name="Ajena")
        HarvestEntry.objects.create(
            placement=mk_plant(foreign, "tomate"), date=timezone.localdate()
        )
        data = export_data(user)
        assert all(not p["harvests"] for s in data["spaces"] for p in s["placements"])


class TestZoneChange:
    def test_zone_saved_and_back_to_perfil(self, logged_client, user):
        response = logged_client.post("/clima/zona/", {"zone": "maipu", "next": "/perfil/"})
        assert response.status_code == 302
        assert response["Location"] == "/perfil/"
        user.refresh_from_db()
        assert user.zone == "maipu"

    def test_unsafe_next_falls_back_to_inicio(self, logged_client):
        response = logged_client.post(
            "/clima/zona/", {"zone": "maipu", "next": "https://evil.example"}
        )
        assert response["Location"] == "/inicio/"

    def test_no_next_keeps_inicio(self, logged_client):
        response = logged_client.post("/clima/zona/", {"zone": "maipu"})
        assert response["Location"] == "/inicio/"


class TestDeletePage:
    def test_confirm_page_lists_email(self, logged_client):
        html = logged_client.get("/perfil/borrar/").content.decode()
        assert "jardinera@example.com" in html
        assert 'method="post"' in html
        assert 'name="email"' in html

    def test_anonymous_redirected(self, client):
        assert client.get("/perfil/borrar/").status_code == 302

    def test_lists_waitlist_signup_when_present(self, logged_client, user):
        """V1: the confirm screen must say the waitlist row goes too."""
        mk_signup(user.email)
        html = logged_client.get("/perfil/borrar/").content.decode()
        assert "lista de espera" in html

    def test_no_waitlist_line_without_signup(self, logged_client):
        html = logged_client.get("/perfil/borrar/").content.decode()
        assert "lista de espera" not in html


class TestDelete:
    def _rich_user(self, user):
        space = mk_space(user)
        pl = mk_plant(space, "lavanda")
        HarvestEntry.objects.create(placement=pl, date=timezone.localdate())
        IssueSighting.objects.create(
            space=space,
            key="crowding:1:2",
            type_label="Muy juntas",
            first_seen=timezone.localdate(),
            last_seen=timezone.localdate(),
        )
        CareTaskState.objects.create(user=user, key="plant-1", done_at=timezone.now())
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-10")
        AchievementUnlock.objects.create(user=user, chain="coleccionista", tier=1)
        EmailLoginCode.issue(user.email)
        digest = _digest(normalize_email(user.email))
        for prefix in ("accounts:code:email:", "accounts:verify:email:"):
            RateLimitCounter.objects.create(
                key=f"{prefix}{digest}:0", count=2, expires_at=timezone.now()
            )

    def test_get_does_not_delete(self, logged_client, user):
        logged_client.get("/perfil/borrar/")
        from django.contrib.auth import get_user_model

        assert get_user_model().objects.filter(pk=user.pk).exists()

    def test_post_requires_csrf(self, user):
        self._rich_user(user)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(user)
        response = csrf_client.post("/perfil/borrar/", {"email": user.email})
        assert response.status_code == 403
        assert Space.objects.filter(user=user).exists()

    def test_wrong_email_keeps_everything(self, logged_client, user):
        self._rich_user(user)
        response = logged_client.post("/perfil/borrar/", {"email": "no-soy@example.com"})
        assert response.status_code == 200  # re-renders with an error
        assert Space.objects.filter(user=user).exists()
        from django.contrib.auth import get_user_model

        assert get_user_model().objects.filter(pk=user.pk).exists()

    def test_correct_email_erases_exactly_own_data(self, logged_client, user, other_user):
        from django.contrib.auth import get_user_model

        self._rich_user(user)
        mk_plant(mk_space(other_user), "tomate")
        PrecautionDone.objects.create(user=other_user, key="helada-2026-12-10")
        RateLimitCounter.objects.create(
            key="accounts:code:ip:deadbeef:0", count=1, expires_at=timezone.now()
        )

        response = logged_client.post("/perfil/borrar/", {"email": user.email})
        assert response.status_code == 302
        assert response["Location"] == "/cuenta-borrada/"

        User = get_user_model()
        assert not User.objects.filter(pk=user.pk).exists()
        assert not Space.objects.filter(user_id=user.pk).exists()
        assert not Placement.objects.filter(space__user_id=user.pk).exists()
        assert not HarvestEntry.objects.filter(placement__space__user_id=user.pk).exists()
        assert not IssueSighting.objects.filter(space__user_id=user.pk).exists()
        assert not CareTaskState.objects.filter(user_id=user.pk).exists()
        assert not PrecautionDone.objects.filter(user_id=user.pk).exists()
        assert not AchievementUnlock.objects.filter(user_id=user.pk).exists()
        assert not EmailLoginCode.objects.filter(email=user.email).exists()
        digest = _digest(normalize_email(user.email))
        assert not RateLimitCounter.objects.filter(key__contains=digest).exists()

        # the other user is untouched, and unrelated counters stay
        assert User.objects.filter(pk=other_user.pk).exists()
        assert Space.objects.filter(user=other_user).count() == 1
        assert PrecautionDone.objects.filter(user=other_user).exists()
        assert RateLimitCounter.objects.filter(key__contains="deadbeef").exists()

    def test_logged_out_after_delete(self, logged_client, user):
        logged_client.post("/perfil/borrar/", {"email": user.email})
        response = logged_client.get("/inicio/")
        assert response.status_code == 302
        assert response["Location"].startswith("/entrar/")

    def test_other_sessions_killed(self, client, user):
        """A second device must not stay signed in after deletion."""
        second = Client()
        second.force_login(user)
        assert Session.objects.count() == 1
        client.force_login(user)
        assert Session.objects.count() == 2
        client.post("/perfil/borrar/", {"email": user.email})
        assert Session.objects.count() == 0
        assert second.get("/inicio/").status_code == 302

    def test_email_match_is_case_insensitive(self, logged_client, user):
        response = logged_client.post("/perfil/borrar/", {"email": user.email.upper()})
        assert response.status_code == 302

    def test_deletes_waitlist_signup_with_same_email(self, logged_client, user):
        """V1: a Signup row keyed by the account email must not survive
        account deletion."""
        mk_signup(user.email)
        logged_client.post("/perfil/borrar/", {"email": user.email})
        assert not Signup.objects.filter(email__iexact=user.email).exists()

    def test_waitlist_match_is_case_insensitive(self, logged_client, user):
        signup = mk_signup("JardinerA@Example.com")
        logged_client.post("/perfil/borrar/", {"email": user.email})
        assert not Signup.objects.filter(pk=signup.pk).exists()

    def test_other_users_signup_untouched(self, logged_client, user, other_user):
        signup = mk_signup(other_user.email)
        mk_signup(user.email)
        logged_client.post("/perfil/borrar/", {"email": user.email})
        assert Signup.objects.filter(pk=signup.pk).exists()

    def test_whatsapp_only_signup_untouched(self, logged_client, user):
        """A signup with no email has nothing to match and stays — those
        people use the 'escribinos' path on the privacy page."""
        signup = mk_signup(None, whatsapp="+5492615551234")
        logged_client.post("/perfil/borrar/", {"email": user.email})
        assert Signup.objects.filter(pk=signup.pk).exists()

    def test_deletion_writes_audit_line_without_pii(self, logged_client, user, caplog):
        """V4: one audit log line per deletion — user id and counts only,
        never the email."""
        space = mk_space(user)
        mk_plant(space, "lavanda")
        mk_signup(user.email)
        with caplog.at_level(logging.INFO, logger="apps.gamification.services"):
            logged_client.post("/perfil/borrar/", {"email": user.email})
        lines = [r.getMessage() for r in caplog.records if "account deleted" in r.getMessage()]
        assert len(lines) == 1
        assert str(user.pk) in lines[0]
        assert user.email not in lines[0]
        assert "signups=1" in lines[0]

    def test_deletes_share_links_and_deadens_the_url(self, logged_client, user, client):
        """A share link must not survive the account: user → space → link
        cascades, and the public URL stops answering."""
        from apps.share.models import ShareLink

        link = ShareLink.issue(mk_space(user))
        public = link.get_absolute_url()
        logged_client.post("/perfil/borrar/", {"email": user.email})
        assert ShareLink.objects.count() == 0
        assert client.get(public).status_code == 404


class TestGoodbye:
    def test_public_page(self, client):
        response = client.get("/cuenta-borrada/")
        assert response.status_code == 200
        assert "cuenta" in response.content.decode()
