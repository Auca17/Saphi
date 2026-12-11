"""dev_login_cookie: DEBUG-only session minting for the browser QA scripts."""

import io

import pytest
from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.core.management import call_command
from django.core.management.base import CommandError

User = get_user_model()


def _key_for(email: str) -> str:
    out = io.StringIO()
    call_command("dev_login_cookie", email=email, stdout=out)
    return out.getvalue().strip()


@pytest.mark.django_db
def test_mints_a_session_that_authenticates(client, settings):
    settings.DEBUG = True
    key = _key_for("qa@example.test")
    user = User.objects.get(email="qa@example.test")
    # The QA flow (dev_qa_seed) marks onboarding done; mirror it here so the
    # assertion exercises the session, not the first-run guide redirect.
    user.onboarding = "done"
    user.save(update_fields=["onboarding"])
    session = SessionStore(session_key=key)
    assert session["_auth_user_id"] == str(user.pk)
    client.cookies["sessionid"] = key
    assert client.get("/inicio/").status_code == 200


@pytest.mark.django_db
def test_reuses_an_existing_user(settings):
    settings.DEBUG = True
    User.objects.create_user("qa@example.test", onboarding="done")
    _key_for("qa@example.test")
    assert User.objects.filter(email="qa@example.test").count() == 1


def test_refuses_when_debug_is_off(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG"):
        _key_for("nope@example.test")
