"""purge_login_codes management command: delete expired code rows."""

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import EmailLoginCode

pytestmark = pytest.mark.django_db


def expire(email):
    EmailLoginCode.objects.filter(email=email).update(
        expires_at=timezone.now() - timezone.timedelta(minutes=1)
    )


class TestPurgeLoginCodes:
    def test_only_expired_codes_are_deleted(self):
        EmailLoginCode.issue("vieja@example.com")
        EmailLoginCode.issue("nueva@example.com")
        expire("vieja@example.com")
        call_command("purge_login_codes")
        remaining = EmailLoginCode.objects.values_list("email", flat=True)
        assert list(remaining) == ["nueva@example.com"]

    def test_reports_how_many_rows_were_deleted(self, capsys):
        EmailLoginCode.issue("vieja@example.com")
        expire("vieja@example.com")
        call_command("purge_login_codes")
        assert "1" in capsys.readouterr().out

    def test_nothing_expired_is_a_noop(self):
        EmailLoginCode.issue("nueva@example.com")
        call_command("purge_login_codes")
        assert EmailLoginCode.objects.count() == 1
