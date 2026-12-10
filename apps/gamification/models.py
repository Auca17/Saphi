"""Gamification persistence (M5).

Only one small table: which achievement tiers have already been
celebrated. Progress itself is never stored — it is recomputed from real
data on every render (see services.py), so nothing can be faked or go
stale.
"""

from django.conf import settings
from django.db import models


class AchievementUnlock(models.Model):
    """'User already saw the celebration for this tier' ledger row."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievement_unlocks"
    )
    chain = models.CharField(max_length=32)
    tier = models.PositiveSmallIntegerField()
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "chain", "tier"], name="unique_unlock_tier"),
        ]

    def __str__(self):
        return f"{self.user} · {self.chain} {self.tier}"
