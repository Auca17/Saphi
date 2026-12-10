"""O4/O5: FunnelEvent — each funnel step is recorded once per user, no PII."""

import pytest

from apps.onboarding.models import FunnelEvent

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("nueva@example.com")


class TestRecord:
    def test_creates_the_event(self, user):
        FunnelEvent.record(user, FunnelEvent.Step.ONBOARDING_STARTED)
        ev = FunnelEvent.objects.get(user=user)
        assert ev.step == FunnelEvent.Step.ONBOARDING_STARTED
        assert ev.created_at is not None

    def test_the_same_step_is_not_duplicated(self, user):
        FunnelEvent.record(user, FunnelEvent.Step.SKIPPED)
        FunnelEvent.record(user, FunnelEvent.Step.SKIPPED)
        assert FunnelEvent.objects.filter(user=user, step="skipped").count() == 1

    def test_distinct_steps_are_all_recorded(self, user):
        FunnelEvent.record(user, FunnelEvent.Step.ONBOARDING_STARTED)
        FunnelEvent.record(user, FunnelEvent.Step.COMPLETED)
        assert FunnelEvent.objects.filter(user=user).count() == 2

    def test_events_are_per_user(self, user, django_user_model):
        other = django_user_model.objects.create_user("otra@example.com")
        FunnelEvent.record(user, FunnelEvent.Step.ONBOARDING_STARTED)
        FunnelEvent.record(other, FunnelEvent.Step.ONBOARDING_STARTED)
        assert FunnelEvent.objects.count() == 2

    def test_only_the_user_fk_is_stored(self, user):
        """O4: no PII beyond the user FK — the model has 4 concrete fields."""
        concrete = {f.name for f in FunnelEvent._meta.fields}
        assert concrete == {"id", "user", "step", "created_at"}


class TestUserOnboardingFields:
    def test_a_new_user_starts_pending_without_coach(self, user):
        assert user.onboarding == "pending"
        assert user.coach_mark is False
