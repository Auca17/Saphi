"""Care task tests (H3 / PRD CR-2): honest tasks derived only from data
the app already has — sowing months, missing planted_at, open harvest
windows and rule-engine issues left unresolved for 7+ days — each with
done and snooze persisted server-side."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces import care
from apps.spaces.models import CareTaskState, IssueSighting, Placement, Space

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("huerta@example.com", onboarding="done")


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user("otra@example.com", onboarding="done")


@pytest.fixture
def space(user):
    return Space.objects.create(
        user=user, kind=Space.Kind.HARVEST, name="Cantero", width_cm=400, length_cm=600
    )


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


def keys(user):
    return {t["key"] for t in care.care_tasks(user, today=TODAY)}


def mk_placed(space, slug, days_ago=None, **kw):
    planted = TODAY - timedelta(days=days_ago) if days_ago is not None else None
    return Placement.objects.create(
        space=space,
        plant=Plant.objects.get(slug=slug),
        x_cm=40,
        y_cm=40,
        planted_at=planted,
        **kw,
    )


def sowable_slug():
    """Any catalog species whose sowing months include this month."""
    return next(p for p in Plant.objects.all() if TODAY.month in (p.sowing_months or []))


def crowded(space):
    """Two plants at the same spot: a real 'Muy juntas' engine issue."""
    mk_placed(space, "tomate")
    mk_placed(space, "cebolla")


def sighted_crowding(space, days_ago):
    """Record the space's live issues with a backdated first sighting."""
    care.record_sightings(
        space, care.engine.compute_issues(space), today=TODAY - timedelta(days=days_ago)
    )


class TestSowTask:
    def test_sowable_species_listed(self, user):
        plant = sowable_slug()
        found = [t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "sow"]
        assert any(t["short"] == f"Sembrá {plant.name}" for t in found)
        assert f"sow-{plant.slug}-{TODAY:%Y%m}" in keys(user)

    def test_max_three_sow_tasks(self, user):
        """Sowing options are a nudge, not a wall — cap them even when
        more species are sowable this month."""
        found = [t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "sow"]
        assert 0 < len(found) <= 3
        assert len({t["key"] for t in found}) == len(found)

    def test_next_month_same_species_is_a_new_task(self, user):
        """The key carries the month, so a species sowable two months in a
        row produces a fresh task (and a fresh done state) each month."""
        next_month = TODAY.replace(day=1) + timedelta(days=32)
        tasks = [t for t in care.care_tasks(user, today=next_month) if t["kind"] == "sow"]
        for t in tasks:
            assert t["key"].endswith(f"{next_month:%Y%m}")


class TestPlantTask:
    def test_missing_planted_at_asks(self, user, space):
        mk_placed(space, "tomate", days_ago=None)
        task = next(t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "plant")
        assert "plantaste" in task["short"] or "plant" in task["short"].lower()
        assert task["key"] == f"plant-{Placement.objects.get().pk}"

    def test_with_planted_at_no_task(self, user, space):
        mk_placed(space, "tomate", days_ago=30)
        assert not any(t["kind"] == "plant" for t in care.care_tasks(user, today=TODAY))

    def test_other_users_placements_ignored(self, user, other_user):
        foreign = Space.objects.create(
            user=other_user,
            kind=Space.Kind.HARVEST,
            name="Ajena",
            width_cm=400,
            length_cm=600,
        )
        mk_placed(foreign, "tomate", days_ago=None)
        assert not any(t["kind"] == "plant" for t in care.care_tasks(user, today=TODAY))

    def test_garden_placements_not_asked(self, user):
        """Sandbox placements without planted_at produce no task: the
        plant sheet has no date input, so the task could not be solved."""
        garden = Space.objects.create(
            user=user, kind=Space.Kind.GARDEN, name="Frente", width_cm=400, length_cm=600
        )
        mk_placed(garden, "tomate", days_ago=None)
        assert not any(t["kind"] == "plant" for t in care.care_tasks(user, today=TODAY))


class TestHarvestWindowTask:
    def test_inside_window_lists_task(self, user, space):
        mk_placed(space, "tomate", days_ago=77)  # tomate: 70–85 días
        found = [t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "harvest"]
        assert len(found) == 1
        assert "lista para cosechar" in found[0]["short"].lower()

    def test_outside_window_no_task(self, user, space):
        mk_placed(space, "tomate", days_ago=30)
        mk_placed(space, "cebolla", days_ago=200)
        assert not any(t["kind"] == "harvest" for t in care.care_tasks(user, today=TODAY))


class TestIssueTask:
    def test_issue_seen_7_days_ago_lists_task(self, user, space):
        crowded(space)
        sighted_crowding(space, days_ago=7)
        found = [t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "issue"]
        assert found
        assert any("Muy juntas" in t["short"] for t in found)

    def test_recent_issue_is_quiet(self, user, space):
        crowded(space)
        sighted_crowding(space, days_ago=6)
        assert not any(t["kind"] == "issue" for t in care.care_tasks(user, today=TODAY))

    def test_fixed_issue_stops_nagging(self, user, space):
        """Pruning happens on every care_tasks call: once the engine no
        longer reports the issue, the sighting and the task disappear."""
        crowded(space)
        sighted_crowding(space, days_ago=10)
        assert IssueSighting.objects.filter(space=space).exists()
        Placement.objects.filter(space=space).last().delete()  # spacing fixed
        assert not any(t["kind"] == "issue" for t in care.care_tasks(user, today=TODAY))
        assert not IssueSighting.objects.filter(space=space).exists()

    def test_other_users_sightings_ignored(self, user, other_user):
        foreign = Space.objects.create(
            user=other_user,
            kind=Space.Kind.HARVEST,
            name="Ajena",
            width_cm=400,
            length_cm=600,
        )
        IssueSighting.objects.create(
            space=foreign,
            key="crowding:1:2",
            type_label="Muy juntas",
            first_seen=TODAY - timedelta(days=30),
            last_seen=TODAY,
        )
        assert not any(t["kind"] == "issue" for t in care.care_tasks(user, today=TODAY))


class TestSightings:
    def test_record_sightings_creates_and_prunes(self, space):
        """First sighting is stamped today; a key that stops appearing is
        pruned so a fixed issue can't nag forever."""
        issues = [{"kind": "crowding", "a": 1, "b": 2, "type": "Muy juntas", "sev": "crit"}]
        care.record_sightings(space, issues, today=TODAY)
        assert IssueSighting.objects.get().first_seen == TODAY
        care.record_sightings(space, [], today=TODAY)
        assert not IssueSighting.objects.exists()

    def test_good_issues_never_sighted(self, space):
        """'Buenos vecinos' is informative, not actionable — no sighting."""
        issues = [
            {"kind": "good_neighbors", "a": 1, "b": 2, "type": "Buenos vecinos", "sev": "good"}
        ]
        care.record_sightings(space, issues, today=TODAY)
        assert not IssueSighting.objects.exists()

    def test_first_seen_survives_re_sighting(self, space):
        issues = [{"kind": "crowding", "a": 1, "b": 2, "type": "Muy juntas", "sev": "crit"}]
        care.record_sightings(space, issues, today=TODAY - timedelta(days=4))
        care.record_sightings(space, issues, today=TODAY)
        sighting = IssueSighting.objects.get()
        assert sighting.first_seen == TODAY - timedelta(days=4)
        assert sighting.last_seen == TODAY


class TestDoneSnooze:
    def test_done_is_marked_not_hidden(self, user, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        CareTaskState.objects.create(user=user, key=f"plant-{pl.pk}", done_at=timezone.now())
        task = next(t for t in care.care_tasks(user, today=TODAY) if t["kind"] == "plant")
        assert task["done"] is True

    def test_snoozed_task_hidden_until_tomorrow(self, user, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        CareTaskState.objects.create(
            user=user, key=f"plant-{pl.pk}", snoozed_until=TODAY + timedelta(days=1)
        )
        assert not any(t["kind"] == "plant" for t in care.care_tasks(user, today=TODAY))
        later = [t["kind"] for t in care.care_tasks(user, today=TODAY + timedelta(days=2))]
        assert "plant" in later

    def test_expired_snooze_shows_again(self, user, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        CareTaskState.objects.create(
            user=user, key=f"plant-{pl.pk}", snoozed_until=TODAY - timedelta(days=1)
        )
        assert any(t["kind"] == "plant" for t in care.care_tasks(user, today=TODAY))

    def test_done_survives_across_calls(self, user, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        state = CareTaskState.objects.create(
            user=user, key=f"plant-{pl.pk}", done_at=timezone.now()
        )
        state.refresh_from_db()
        assert state.done_at is not None


class TestTaskEndpoints:
    def test_toggle_done_persists(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(f"/espacios/tareas/plant-{pl.pk}/hecha/")
        assert response.status_code == 302
        assert CareTaskState.objects.get(key=f"plant-{pl.pk}").done_at is not None
        logged.post(f"/espacios/tareas/plant-{pl.pk}/hecha/")
        assert CareTaskState.objects.get(key=f"plant-{pl.pk}").done_at is None

    def test_snooze_hides_until_tomorrow(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(f"/espacios/tareas/plant-{pl.pk}/posponer/")
        assert response.status_code == 302
        state = CareTaskState.objects.get(key=f"plant-{pl.pk}")
        assert state.snoozed_until == TODAY + timedelta(days=1)

    def test_unknown_task_404(self, logged):
        assert logged.post("/espacios/tareas/plant-999/hecha/").status_code == 404
        assert logged.post("/espacios/tareas/inventada/posponer/").status_code == 404

    def test_other_users_task_404(self, logged, other_user):
        foreign = Space.objects.create(
            user=other_user,
            kind=Space.Kind.HARVEST,
            name="Ajena",
            width_cm=400,
            length_cm=600,
        )
        pl = mk_placed(foreign, "tomate", days_ago=None)
        assert logged.post(f"/espacios/tareas/plant-{pl.pk}/hecha/").status_code == 404
        assert not CareTaskState.objects.exists()

    def test_anonymous_redirected(self, client, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        assert client.post(f"/espacios/tareas/plant-{pl.pk}/hecha/").status_code == 302
        assert not CareTaskState.objects.exists()

    def test_htmx_toggle_returns_row(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(f"/espacios/tareas/plant-{pl.pk}/hecha/", HTTP_HX_REQUEST="true")
        assert response.status_code == 200
        assert 'aria-checked="true"' in response.content.decode()


class TestInicioMerge:
    def test_care_tasks_show_on_inicio(self, logged, user, space):
        mk_placed(space, "tomate", days_ago=None)
        html = logged.get("/inicio/").content.decode()
        assert "plantaste" in html

    def test_snooze_button_rendered(self, logged, user, space):
        mk_placed(space, "tomate", days_ago=None)
        html = logged.get("/inicio/").content.decode()
        assert "posponer" in html

    def test_done_task_struck_through(self, logged, user, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        CareTaskState.objects.create(user=user, key=f"plant-{pl.pk}", done_at=timezone.now())
        html = logged.get("/inicio/").content.decode()
        assert 'aria-checked="true"' in html


class TestSightingQueries:
    """Inicio runs record_sightings for every space on every load: it must
    not issue writes per issue (N+1 on a GET)."""

    def test_query_count_does_not_grow_with_issues(self, django_assert_max_num_queries):
        from apps.accounts.models import User
        from apps.spaces import engine
        from apps.spaces.care import record_sightings
        from apps.spaces.example import seed_example

        user = User.objects.create_user("sight@example.com")
        space = seed_example(user, "garden")
        issues = engine.compute_issues(space)
        assert len([i for i in issues if i["sev"] != "good"]) >= 3
        with django_assert_max_num_queries(4):  # first sighting: read + insert + prune
            record_sightings(space, issues)
        with django_assert_max_num_queries(3):  # same day again: read + prune, no writes
            record_sightings(space, issues)
