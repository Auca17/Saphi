"""The owner marks the stage of a plant by eye; the app only reminds them
when that stage has lasted as long as it usually does."""

import json
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces.care import care_tasks
from apps.spaces.growth import next_stage_due
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("ana@example.com")


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def pl(user):
    space = Space.objects.create(user=user, name="Huerta", width_cm=300, length_cm=300)
    return Placement.objects.create(
        space=space, plant=Plant.objects.get(slug="tomate"), x_cm=100, y_cm=100
    )


def patch(client, pl, body):
    return client.patch(
        reverse("api-placement", args=[pl.space_id, pl.pk]),
        json.dumps(body),
        content_type="application/json",
    )


def sheet(client, pl):
    return client.get(reverse("api-placement-sheet", args=[pl.space_id, pl.pk])).json()


def mark(pl, stage, days_ago):
    pl.stage = stage
    pl.stage_set_at = timezone.localdate() - timedelta(days=days_ago)
    pl.save()


def test_marking_a_stage_wins_over_the_estimate(auth, pl):
    assert patch(auth, pl, {"stage_own": "flor"}).status_code == 200
    pl.refresh_from_db()
    assert (pl.stage, pl.stage_set_at) == ("flor", timezone.localdate())
    data = sheet(auth, pl)
    assert data["stage"] == "flor" and data["stage_due"] is None


def test_the_mark_can_go_back_to_the_estimate(auth, pl):
    mark(pl, "flor", 3)
    assert patch(auth, pl, {"stage_own": None}).status_code == 200
    pl.refresh_from_db()
    assert (pl.stage, pl.stage_set_at) == ("", None)


def test_unknown_stage_is_refused(auth, pl):
    res = patch(auth, pl, {"stage_own": "adulta"})
    assert res.status_code == 400 and "stage_own" in res.json()["fields"]
    pl.refresh_from_db()
    assert pl.stage == ""


def test_moving_the_plant_does_not_restart_the_reminder(auth, pl):
    mark(pl, "brote", 40)
    before = pl.stage_set_at
    patch(auth, pl, {"x": 120, "stage_own": "brote"})
    pl.refresh_from_db()
    assert (pl.x_cm, pl.stage_set_at) == (120, before)


def test_someone_elses_plant_is_not_reachable(client, django_user_model, pl):
    client.force_login(django_user_model.objects.create_user("beto@example.com"))
    assert patch(client, pl, {"stage_own": "flor"}).status_code == 404


def test_the_reminder_waits_for_the_usual_time(pl):
    # tomato: first harvest at 70 days, so a seedling lasts about 18
    mark(pl, "brote", 17)
    assert next_stage_due(pl) is None
    mark(pl, "brote", 18)
    assert next_stage_due(pl) == "crecimiento"
    # the last stage has nowhere to go, and no mark means no reminder
    mark(pl, "fruto", 900)
    assert next_stage_due(pl) is None
    pl.stage, pl.stage_set_at = "", None
    assert next_stage_due(pl) is None


def test_the_app_suggests_and_never_moves_the_plant(auth, user, pl):
    mark(pl, "brote", 60)
    data = sheet(auth, pl)
    assert data["stage"] == "brote"
    assert data["stage_due"]["key"] == "crecimiento"
    task = next(t for t in care_tasks(user) if t["kind"] == "stage")
    assert "ya cambió de etapa" in str(task["short"])
    assert task["url"].endswith(f"?planta={pl.pk}")


def test_not_yet_restarts_the_count(auth, user, pl):
    mark(pl, "brote", 60)
    patch(auth, pl, {"stage_own": "brote", "stage_seen": True})
    pl.refresh_from_db()
    assert (pl.stage, pl.stage_set_at) == ("brote", timezone.localdate())
    assert not [t for t in care_tasks(user) if t["kind"] == "stage"]
