"""O4/O5: staff-only funnel stats page inside the Django admin."""

import re
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.onboarding.models import FunnelEvent

pytestmark = pytest.mark.django_db

STATS_URL = "/admin/onboarding/funnelevent/stats/"


@pytest.fixture
def staff_client(client, django_user_model):
    user = django_user_model.objects.create_user("staff@example.com", is_staff=True)
    client.force_login(user)
    return client


def count_in_row(html, label):
    """Extract the <td> count that follows a step label cell."""
    match = re.search(rf"{re.escape(label)}\s*</td>\s*<td>(\d+)</td>", html)
    assert match, f"row for {label!r} not found"
    return int(match.group(1))


class TestAccess:
    def test_anonymous_is_redirected_to_admin_login(self, client):
        response = client.get(STATS_URL)
        assert response.status_code == 302
        assert "/admin/login/" in response.url

    def test_non_staff_is_redirected_to_admin_login(self, client, django_user_model):
        user = django_user_model.objects.create_user("vecina@example.com")
        client.force_login(user)
        response = client.get(STATS_URL)
        assert response.status_code == 302
        assert "/admin/login/" in response.url

    def test_staff_gets_the_page(self, staff_client):
        assert staff_client.get(STATS_URL).status_code == 200


class TestFunnelStats:
    def test_counts_and_conversion(self, staff_client, django_user_model):
        """One full funnel + one started-only: 2 started, 50% conversions."""
        full = django_user_model.objects.create_user("full@example.com")
        only_started = django_user_model.objects.create_user("solo@example.com")
        for step in (
            FunnelEvent.Step.ONBOARDING_STARTED,
            FunnelEvent.Step.STEP_1_DONE,
            FunnelEvent.Step.STEP_2_DONE,
            FunnelEvent.Step.STEP_3_DONE,
            FunnelEvent.Step.COMPLETED,
            FunnelEvent.Step.FIRST_SPACE_CREATED,
        ):
            FunnelEvent.record(full, step)
        FunnelEvent.record(only_started, FunnelEvent.Step.ONBOARDING_STARTED)

        html = staff_client.get(STATS_URL).content.decode()
        Step = FunnelEvent.Step
        assert count_in_row(html, Step.ONBOARDING_STARTED.label) == 2
        assert count_in_row(html, Step.STEP_1_DONE.label) == 1
        assert count_in_row(html, Step.STEP_2_DONE.label) == 1
        assert count_in_row(html, Step.STEP_3_DONE.label) == 1
        assert count_in_row(html, Step.COMPLETED.label) == 1
        assert count_in_row(html, Step.SKIPPED.label) == 0
        assert count_in_row(html, Step.FIRST_SPACE_CREATED.label) == 1
        # 1 of 2 starters completed and created a first space.
        assert "50%" in html

    def test_empty_funnel_shows_dash_for_conversion(self, staff_client):
        html = staff_client.get(STATS_URL).content.decode()
        assert "—" in html

    def test_median_time_to_first_space(self, staff_client, django_user_model):
        """Per-user delta between started and first space; median is rendered."""
        now = timezone.now()
        # Deltas of 1:00, 2:00 and 5:00 -> median "2:00".
        for email, seconds in [
            ("a@example.com", 60),
            ("b@example.com", 120),
            ("c@example.com", 300),
        ]:
            user = django_user_model.objects.create_user(email)
            started = FunnelEvent.record(user, FunnelEvent.Step.ONBOARDING_STARTED)
            FunnelEvent.objects.filter(pk=started.pk).update(
                created_at=now - timedelta(seconds=seconds)
            )
            FunnelEvent.record(user, FunnelEvent.Step.FIRST_SPACE_CREATED)
        # A starter without a first space must not skew the median.
        pending = django_user_model.objects.create_user("pending@example.com")
        FunnelEvent.record(pending, FunnelEvent.Step.ONBOARDING_STARTED)

        html = staff_client.get(STATS_URL).content.decode()
        assert "2:00" in html
