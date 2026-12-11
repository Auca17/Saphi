"""Transactional emails: multipart bodies, the leaf CID mark, send-once rules.

Covers the three transactional sends — the login code, the one-time welcome
after the first sign-in, and the account-deleted confirmation — through the
public interfaces (the login views and the deletion view).
"""

import re

import pytest
from django.core import mail

pytestmark = pytest.mark.django_db

EMAIL_URL = "/entrar/"
CODE_URL = "/entrar/codigo/"


def html_part(message):
    """The text/html alternative, asserting one exists."""
    html = next(
        (body for body, mime in getattr(message, "alternatives", []) if mime == "text/html"),
        None,
    )
    assert html is not None, "expected a text/html alternative"
    return html


def sign_in(client, email="vecina@example.com"):
    """Drive the full login flow; returns the last response."""
    client.post(EMAIL_URL, {"email": email})
    code = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    return client.post(CODE_URL, {"code": code})


class TestLoginCodeEmail:
    def test_is_multipart_with_code_in_both_parts(self, client):
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        message = mail.outbox[0]
        assert message.to == ["vecina@example.com"]
        html = html_part(message)
        digits = re.search(r"\b(\d{6})\b", message.body).group(1)
        # the code is one contiguous, copyable run of digits in both parts
        assert digits in html
        assert len(message.body) > 0

    def test_code_never_reaches_the_subject(self, client):
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        message = mail.outbox[0]
        assert not re.search(r"\d", message.subject)
        assert message.subject == "Tu código para entrar a Saphi"

    def test_html_is_table_layout_with_inline_styles(self, client):
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        html = html_part(mail.outbox[0])
        assert "<table" in html
        assert 'style="' in html
        # dark-mode friendly with a readable light fallback
        assert "prefers-color-scheme" in html

    def test_leaf_mark_is_a_cid_attachment_not_svg(self, client):
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        message = mail.outbox[0]
        html = html_part(message)
        assert "cid:saphi-leaf" in html
        assert "<svg" not in html and "http" not in html.split("cid:saphi-leaf")[0][-60:]
        attached_ids = [a.get("Content-ID", "") for a in message.attachments]
        assert any("saphi-leaf" in cid for cid in attached_ids)
        # CID resolution needs multipart/related, not multipart/mixed
        assert message.mixed_subtype == "related"

    def test_copy_is_rioplatense_and_mentions_expiry(self, client):
        client.post(EMAIL_URL, {"email": "vecina@example.com"})
        message = mail.outbox[0]
        for part in (message.body, html_part(message)):
            assert "10 minutos" in part
            assert "ignor" in part  # "si no fuiste vos, ignorá este mail"


class TestWelcomeEmail:
    def test_first_login_sends_the_welcome(self, client, django_user_model):
        sign_in(client)
        assert len(mail.outbox) == 2
        welcome = mail.outbox[1]
        assert welcome.to == ["vecina@example.com"]
        html_part(welcome)
        user = django_user_model.objects.get(email="vecina@example.com")
        assert user.welcome_sent_at is not None

    def test_welcome_is_sent_only_once(self, client, django_user_model):
        sign_in(client)
        client.logout()
        sign_in(client)
        # code email + welcome on first login; only a code email on the second
        assert len(mail.outbox) == 3
        assert len({m.subject for m in mail.outbox}) == 2
        assert sum(m.subject != "Tu código para entrar a Saphi" for m in mail.outbox) == 1


class TestAccountDeletedEmail:
    def test_deleting_the_account_sends_a_confirmation(self, client, django_user_model):
        user = django_user_model.objects.create_user("vecina@example.com")
        client.force_login(user)
        response = client.post("/perfil/borrar/", {"email": "vecina@example.com"})
        assert response.status_code == 302
        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["vecina@example.com"]
        assert "borr" in (message.subject + message.body + html_part(message)).lower()
        assert not django_user_model.objects.filter(email="vecina@example.com").exists()

    def test_wrong_email_sends_nothing(self, client, django_user_model):
        user = django_user_model.objects.create_user("vecina@example.com")
        client.force_login(user)
        client.post("/perfil/borrar/", {"email": "otra@example.com"})
        assert len(mail.outbox) == 0
        assert django_user_model.objects.filter(email="vecina@example.com").exists()
