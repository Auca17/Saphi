"""EmailLoginCode: random 6-digit codes, hashed at rest, single use, expiring."""

import re

import pytest
from django.utils import timezone

from apps.accounts.models import EmailLoginCode

pytestmark = pytest.mark.django_db

EMAIL = "vecina@example.com"


def issue(email=EMAIL):
    """Issue a code and return (plaintext, row)."""
    code = EmailLoginCode.issue(email)
    return code, EmailLoginCode.objects.get(email=email.lower())


class TestIssue:
    def test_issue_returns_a_six_digit_code(self):
        code, _ = issue()
        assert re.fullmatch(r"\d{6}", code)

    def test_code_is_stored_hashed_never_in_plaintext(self, settings):
        # conftest swaps in a fast hasher; assert the production default here.
        settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
        code, row = issue()
        assert row.code_hash != code
        assert code not in row.code_hash
        assert row.code_hash.startswith("pbkdf2_sha256$")

    def test_code_expires_in_ten_minutes(self):
        _, row = issue()
        delta = row.expires_at - timezone.now()
        assert 590 <= delta.total_seconds() <= 600

    def test_one_active_code_per_email(self):
        issue()
        issue()
        assert EmailLoginCode.objects.filter(email=EMAIL).count() == 1

    def test_reissuing_replaces_the_old_code(self):
        old_code, _ = issue()
        new_code, row = issue()
        while new_code == old_code:  # 1-in-a-million collision, keep deterministic
            new_code, row = issue()
        assert row.attempts == 0
        assert row.verify(old_code) == EmailLoginCode.Result.INVALID
        # the row was replaced: the old attempt spent one try on the new code
        assert EmailLoginCode.objects.filter(email=EMAIL).count() == 1


class TestCheck:
    def test_correct_code_verifies(self):
        code, row = issue()
        assert row.verify(code) == EmailLoginCode.Result.OK

    def test_codes_are_single_use(self):
        code, row = issue()
        row.verify(code)
        assert not EmailLoginCode.objects.filter(email=EMAIL).exists()

    def test_wrong_code_is_invalid_and_counts_an_attempt(self):
        code, row = issue()
        wrong = "000000" if code != "000000" else "111111"
        assert row.verify(wrong) == EmailLoginCode.Result.INVALID
        row.refresh_from_db()
        assert row.attempts == 1

    def test_expired_code_is_invalid(self):
        code, row = issue()
        row.expires_at = timezone.now() - timezone.timedelta(seconds=1)
        row.save(update_fields=["expires_at"])
        assert row.verify(code) == EmailLoginCode.Result.INVALID

    def test_five_wrong_attempts_invalidate_the_code(self):
        code, row = issue()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(4):
            assert row.verify(wrong) == EmailLoginCode.Result.INVALID
        assert row.verify(wrong) == EmailLoginCode.Result.LOCKED

    def test_locked_code_rejects_even_the_correct_code(self):
        code, row = issue()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            row.verify(wrong)
        assert row.verify(code) == EmailLoginCode.Result.LOCKED

    def test_locked_code_stops_counting_attempts(self):
        code, row = issue()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(6):
            row.verify(wrong)
        row.refresh_from_db()
        assert row.attempts == 5

    def test_attempts_do_not_increment_on_success(self):
        code, row = issue()
        row.verify(code)
        assert EmailLoginCode.objects.filter(email=EMAIL, attempts__gt=0).count() == 0

    def test_email_lookup_is_case_insensitive(self):
        code, _ = issue("Vecina@Example.com")
        row = EmailLoginCode.objects.get(email="vecina@example.com")
        assert row.verify(code) == EmailLoginCode.Result.OK


class TestConcurrentVerify:
    """Two requests holding stale copies of the same row must not race."""

    def two_rows(self, email=EMAIL):
        """Two stale instances of the same database row."""
        return (
            EmailLoginCode.objects.get(email=email),
            EmailLoginCode.objects.get(email=email),
        )

    def test_only_one_concurrent_success_is_accepted(self):
        code, _ = issue()
        first, second = self.two_rows()
        results = [first.verify(code), second.verify(code)]
        assert results.count(EmailLoginCode.Result.OK) == 1
        assert not EmailLoginCode.objects.filter(email=EMAIL).exists()

    def test_wrong_attempts_are_counted_atomically(self):
        code, _ = issue()
        wrong = "000000" if code != "000000" else "111111"
        # attempts at 3; two stale copies each try a wrong code: the DB
        # must record both attempts (4, then 5) — not lose one to a
        # read-modify-write race.
        EmailLoginCode.objects.filter(email=EMAIL).update(attempts=3)
        first, second = self.two_rows()
        assert first.verify(wrong) == EmailLoginCode.Result.INVALID
        assert second.verify(wrong) == EmailLoginCode.Result.LOCKED
        assert EmailLoginCode.objects.get(email=EMAIL).attempts == 5

    def test_attempts_never_exceed_the_max_under_contention(self):
        code, _ = issue()
        wrong = "000000" if code != "000000" else "111111"
        EmailLoginCode.objects.filter(email=EMAIL).update(attempts=EmailLoginCode.MAX_ATTEMPTS - 1)
        copies = [
            EmailLoginCode.objects.get(email=EMAIL),
            EmailLoginCode.objects.get(email=EMAIL),
            EmailLoginCode.objects.get(email=EMAIL),
        ]
        results = [row.verify(wrong) for row in copies]
        assert EmailLoginCode.Result.OK not in results
        assert EmailLoginCode.objects.get(email=EMAIL).attempts == EmailLoginCode.MAX_ATTEMPTS
