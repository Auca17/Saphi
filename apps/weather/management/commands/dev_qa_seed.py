"""dev_qa_seed — deterministic demo data for the browser QA script.

DEBUG-only companion of `dev_login_cookie`: points the QA user at a
Mendoza zone, seeds both example spaces, creates a demo nursery (so the
/v/ and /l/ landing variants are reachable) and loads a fixed 5-day
forecast — granizo today, Zonda tomorrow, then calor, lluvia and helada —
so every weather UI state renders during the checks. Prints a JSON blob
for the script. Refuses to run when DEBUG is off.
"""

import json
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.share.models import ShareLink
from apps.spaces.example import seed_example
from apps.spaces.models import HarvestEntry, Space
from apps.waitlist.models import Nursery, Signup, Zone

from ...models import Forecast

# (offset days, weather_code, max °C, min °C, rain mm, rain %, gusts km/h, min humidity %)
DAYS = [
    (0, 96, 24.0, 13.0, 8.0, 60, 35.0, 50.0),  # granizo hoy
    (1, 1, 36.0, 19.0, 0.0, 0, 58.0, 10.0),  # Zonda mañana
    (2, 1, 33.0, 20.0, 0.0, 0, 18.0, 42.0),  # calor
    (3, 61, 21.0, 12.0, 24.0, 90, 25.0, 72.0),  # lluvia fuerte
    (4, 0, 15.0, 1.0, 0.0, 0, 12.0, 58.0),  # helada
]


class Command(BaseCommand):
    help = "Seed QA demo data (user zone, example spaces, forecast). DEBUG only."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("dev_qa_seed only works with DEBUG=True")
        user, _ = get_user_model().objects.get_or_create(email=options["email"].strip().lower())
        updates = {}
        if user.zone != Zone.CAPITAL:
            updates["zone"] = Zone.CAPITAL
        # Onboarding QA states: guide already completed, coach mark armed so
        # the sandbox overlay renders for the "coach" page check.
        if user.onboarding != "done":
            updates["onboarding"] = "done"
        if not user.coach_mark:
            updates["coach_mark"] = True
        if updates:
            for field, value in updates.items():
                setattr(user, field, value)
            user.save(update_fields=list(updates))
        nursery, _ = Nursery.objects.get_or_create(
            slug="vivero-demo",
            defaults={
                "name": "Vivero Demo",
                "zone": Zone.CAPITAL,
                "contact_name": "Demo",
            },
        )
        # A matching Signup so /guia/ shows the O2 prefill + greeting.
        Signup.objects.get_or_create(
            email=user.email,
            defaults={
                "name": "QA",
                "zone": Zone.CAPITAL,
                "space_type": Signup.SpaceType.BALCON,
                "nursery": nursery,
                "source": "qr",
                "consent_at": timezone.now(),
            },
        )
        garden = seed_example(user, Space.Kind.GARDEN)
        harvest = seed_example(user, Space.Kind.HARVEST)
        # The shared plan page /p/<token>/ is measured like any public page.
        share = ShareLink.issue(garden)

        today = timezone.localdate()

        # Harvest-log fixture: one tomate inside its window (70–85 días)
        # with two entries, so the Cosecha timeline shows the
        # 'Lista para cosechar' badge, the dots and the season summary;
        # hinojo keeps no planted_at so the honest inline ask renders.
        tomate = harvest.placements.filter(plant__slug="tomate").first()
        if tomate:
            tomate.planted_at = today - timedelta(days=77)
            tomate.save(update_fields=["planted_at"])
            for off, amount, unit in ((6, "1.20", "kg"), (1, "0.80", "kg")):
                HarvestEntry.objects.get_or_create(
                    placement=tomate,
                    date=today - timedelta(days=off),
                    defaults={"amount": amount, "unit": unit},
                )
        hinojo = harvest.placements.filter(plant__slug="hinojo").first()
        if hinojo:
            hinojo.planted_at = None
            hinojo.save(update_fields=["planted_at"])
        days = []
        for off, code, hi, lo, rain, prob, gusts, humidity in DAYS:
            day = today + timedelta(days=off)
            Forecast.objects.update_or_create(
                zone=Zone.CAPITAL,
                date=day,
                defaults={
                    "temperature_max_c": hi,
                    "temperature_min_c": lo,
                    "precipitation_mm": rain,
                    "precipitation_probability": prob,
                    "wind_gusts_kmh": gusts,
                    "humidity_min_pct": humidity,
                    "weather_code": code,
                },
            )
            days.append(day)

        self.stdout.write(
            json.dumps(
                {
                    "email": user.email,
                    "zone": Zone.CAPITAL.value,
                    "nursery_slug": nursery.slug,
                    "garden_pk": garden.pk,
                    "harvest_pk": harvest.pk,
                    "share_token": share.token,
                    "hail_day": days[0].isoformat(),
                    "zonda_day": days[1].isoformat(),
                }
            )
        )
