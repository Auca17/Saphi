"""Daily forecast refresh for every zone in use (Render cron, ~06:00 ART).

Per-zone failures are logged and skipped — the zone keeps its last good rows.
The command exits non-zero only when EVERY zone failed, so a partial outage
does not page anyone while stale data is still useful.
"""

import logging

from django.core.management.base import BaseCommand, CommandError

from apps.weather import services

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Fetch the 5-day Open-Meteo forecast for every zone in use."

    def handle(self, *args, **options):
        zones = services.zones_in_use()
        failures = []
        for zone in zones:
            try:
                days = services.refresh_zone(zone)
                self.stdout.write(f"{zone.value}: {days} days saved")
            except Exception as exc:  # keep last good data; report at the end
                logger.exception("fetch_forecast failed for zone %s", zone.value)
                self.stderr.write(f"{zone.value}: FAILED ({exc})")
                failures.append(zone.value)
        if len(failures) == len(zones):
            raise CommandError(f"fetch_forecast: all {len(zones)} zones failed")
