"""Delete expired login codes and rate-limit counters — run daily (Render cron)."""

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import EmailLoginCode, RateLimitCounter


class Command(BaseCommand):
    help = "Delete expired email login codes."

    def handle(self, *args, **options):
        deleted, _ = EmailLoginCode.objects.filter(expires_at__lt=timezone.now()).delete()
        self.stdout.write(f"Deleted {deleted} expired login code(s).")
        counters, _ = RateLimitCounter.objects.filter(expires_at__lt=timezone.now()).delete()
        self.stdout.write(f"Deleted {counters} expired rate-limit counter(s).")
