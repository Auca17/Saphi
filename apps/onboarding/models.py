"""First-party funnel metrics for the guided first-run onboarding (O4).

No third-party analytics, no PII beyond the user FK: each row is just
(user, step, created_at), deduplicated so a replayed guide never double
counts. The admin stats page aggregates these rows.
"""

from django.conf import settings
from django.db import models


class FunnelEvent(models.Model):
    """One funnel step reached by one user, at most once."""

    class Step(models.TextChoices):
        ONBOARDING_STARTED = "onboarding_started"
        STEP_1_DONE = "step_1_done"
        STEP_2_DONE = "step_2_done"
        STEP_3_DONE = "step_3_done"
        SKIPPED = "skipped"
        COMPLETED = "completed"
        FIRST_SPACE_CREATED = "first_space_created"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="funnel_events"
    )
    step = models.CharField(max_length=24, choices=Step.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "step"], name="unique_funnel_step_per_user")
        ]

    @classmethod
    def record(cls, user, step):
        """Insert the event once per (user, step); returns the row."""
        obj, _ = cls.objects.get_or_create(user=user, step=step)
        return obj

    def __str__(self):
        return f"{self.user.email}: {self.step}"
