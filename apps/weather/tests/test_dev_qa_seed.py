"""dev_qa_seed: DEBUG-only demo data for the browser QA scripts.

The fixture must produce a granizo alert today, a Zonda alert tomorrow
and a full 5-day strip so /inicio/, the day sheet and the sandbox pages
render their real states for the overflow/a11y checks.
"""

import io
import json

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.spaces.models import Space
from apps.weather import services
from apps.weather.models import Forecast

User = get_user_model()


def _seed(email="qa@example.test"):
    out = io.StringIO()
    call_command("dev_qa_seed", email=email, stdout=out)
    return json.loads(out.getvalue())


def test_refuses_when_debug_is_off(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG"):
        _seed()


@pytest.mark.django_db
def test_seeds_spaces_forecasts_and_nursery(settings):
    settings.DEBUG = True
    data = _seed()
    user = User.objects.get(email="qa@example.test")
    assert user.zone == "capital"
    assert data["garden_pk"] == user.spaces.get(kind=Space.Kind.GARDEN).pk
    assert data["harvest_pk"] == user.spaces.get(kind=Space.Kind.HARVEST).pk
    assert Forecast.objects.filter(zone="capital").count() == 5

    today = timezone.localdate()
    days = list(Forecast.objects.filter(zone="capital").order_by("date"))
    assert services.alerts_for_day(days[0]) == ["granizo"]
    assert "zonda" in services.alerts_for_day(days[1])
    assert days[0].date == today

    # The demo nursery makes /v/<slug>/ and /l/<slug>/ reachable.
    from apps.waitlist.models import Nursery

    assert Nursery.objects.get(slug=data["nursery_slug"]).is_active


@pytest.mark.django_db
def test_seeded_pages_render_for_the_qa_user(client, settings):
    settings.DEBUG = True
    data = _seed()
    client.force_login(User.objects.get(email="qa@example.test"))
    assert client.get("/inicio/").status_code == 200
    assert client.get(f"/clima/dia/{data['hail_day']}/").status_code == 200
    assert client.get(f"/espacios/{data['garden_pk']}/").status_code == 200


@pytest.mark.django_db
def test_seed_is_idempotent(settings):
    settings.DEBUG = True
    _seed()
    _seed()
    assert Forecast.objects.filter(zone="capital").count() == 5
    assert Space.objects.count() == 2
