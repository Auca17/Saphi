"""Harvest log tests (H1): entries on a placement in a harvest space,
listed latest-first on the plant sheet, deleted with the placement."""

import json
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces.models import HarvestEntry, Placement, Space

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("huerta@example.com", onboarding="done")


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user("otra@example.com", onboarding="done")


@pytest.fixture
def harvest_space(user):
    return Space.objects.create(
        user=user, kind=Space.Kind.HARVEST, name="Cantero", width_cm=120, length_cm=300
    )


@pytest.fixture
def garden_space(user):
    return Space.objects.create(
        user=user, kind=Space.Kind.GARDEN, name="Frente", width_cm=400, length_cm=600
    )


@pytest.fixture
def tomato(harvest_space):
    return Placement.objects.create(
        space=harvest_space, plant=Plant.objects.get(slug="tomate"), x_cm=40, y_cm=40
    )


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


def _post(client, space, pl, data):
    return client.post(
        f"/api/espacios/{space.pk}/plantas/{pl.pk}/cosechas/",
        data=json.dumps(data),
        content_type="application/json",
    )


class TestCreate:
    def test_full_entry(self, logged, harvest_space, tomato):
        response = _post(
            logged,
            harvest_space,
            tomato,
            {"date": TODAY.isoformat(), "amount": 12, "unit": "unidades", "note": "los primeros"},
        )
        assert response.status_code == 201
        entry = tomato.harvests.get()
        assert entry.date == TODAY
        assert float(entry.amount) == 12
        assert entry.unit == "unidades"
        assert entry.note == "los primeros"

    def test_date_defaults_to_today(self, logged, harvest_space, tomato):
        response = _post(logged, harvest_space, tomato, {})
        assert response.status_code == 201
        assert tomato.harvests.get().date == TODAY

    def test_amount_is_optional(self, logged, harvest_space, tomato):
        response = _post(logged, harvest_space, tomato, {"unit": "atados"})
        assert response.status_code == 201
        entry = tomato.harvests.get()
        assert entry.amount is None
        assert entry.unit == "atados"

    def test_default_unit_unidades(self, logged, harvest_space, tomato):
        _post(logged, harvest_space, tomato, {"amount": 500, "unit": "g"})
        assert tomato.harvests.get().unit == "g"

    def test_future_date_rejected(self, logged, harvest_space, tomato):
        response = _post(
            logged,
            harvest_space,
            tomato,
            {"date": (TODAY + timedelta(days=1)).isoformat()},
        )
        assert response.status_code == 400
        assert not tomato.harvests.exists()

    def test_bad_date_rejected(self, logged, harvest_space, tomato):
        assert _post(logged, harvest_space, tomato, {"date": "ayer"}).status_code == 400

    def test_bad_unit_rejected(self, logged, harvest_space, tomato):
        assert _post(logged, harvest_space, tomato, {"unit": "litros"}).status_code == 400

    @pytest.mark.parametrize("amount", [0, -3, 100000, float("nan")])
    def test_bad_amount_rejected(self, logged, harvest_space, tomato, amount):
        assert _post(logged, harvest_space, tomato, {"amount": amount}).status_code == 400

    def test_decimal_amount_accepted(self, logged, harvest_space, tomato):
        response = _post(logged, harvest_space, tomato, {"amount": 1.5, "unit": "kg"})
        assert response.status_code == 201
        assert float(tomato.harvests.get().amount) == 1.5

    def test_note_is_optional_and_truncated(self, logged, harvest_space, tomato):
        _post(logged, harvest_space, tomato, {"note": "x" * 300})
        assert len(tomato.harvests.get().note) == 200

    def test_garden_placement_rejected(self, logged, garden_space):
        """Harvests are only logged inside harvest spaces — logging a
        flower bed 'cosecha' would blur the feature's meaning."""
        pl = Placement.objects.create(
            space=garden_space, plant=Plant.objects.get(slug="lavanda"), x_cm=100, y_cm=100
        )
        assert _post(logged, garden_space, pl, {}).status_code == 400

    def test_invalid_json(self, logged, harvest_space, tomato):
        response = logged.post(
            f"/api/espacios/{harvest_space.pk}/plantas/{tomato.pk}/cosechas/",
            data="no json",
            content_type="application/json",
        )
        assert response.status_code == 400


class TestScoping:
    def test_anonymous_redirected(self, client, harvest_space, tomato):
        assert _post(client, harvest_space, tomato, {}).status_code == 302

    def test_other_users_space_404(self, logged, other_user, harvest_space, tomato):
        """Space pk exists but belongs to another user → 404, never a leak."""
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        pl = Placement.objects.create(
            space=foreign, plant=Plant.objects.get(slug="tomate"), x_cm=40, y_cm=40
        )
        assert _post(logged, foreign, pl, {}).status_code == 404
        assert not pl.harvests.exists()

    def test_placement_from_other_space_404(self, logged, harvest_space, garden_space, tomato):
        """The placement must live inside the addressed space."""
        other_pl = Placement.objects.create(
            space=garden_space, plant=Plant.objects.get(slug="lavanda"), x_cm=100, y_cm=100
        )
        assert _post(logged, harvest_space, other_pl, {}).status_code == 404


class TestSheetList:
    def test_sheet_lists_harvests_latest_first(self, logged, harvest_space, tomato):
        old = HarvestEntry.objects.create(
            placement=tomato, date=TODAY - timedelta(days=10), unit="unidades"
        )
        new = HarvestEntry.objects.create(placement=tomato, date=TODAY, amount=2, unit="kg")
        response = logged.get(f"/api/espacios/{harvest_space.pk}/plantas/{tomato.pk}/hoja/")
        assert response.status_code == 200
        harvests = response.json()["harvests"]
        assert [h["id"] for h in harvests] == [new.pk, old.pk]
        assert harvests[0]["date"] == TODAY.isoformat()
        assert harvests[0]["amount"] == 2
        assert harvests[0]["unit"] == "kg"
        assert harvests[0]["unit_label"] == "kg"

    def test_sheet_harvests_scoped_to_owner(self, client, other_user, harvest_space, tomato):
        client.force_login(other_user)
        assert (
            client.get(f"/api/espacios/{harvest_space.pk}/plantas/{tomato.pk}/hoja/").status_code
            == 404
        )


class TestDelete:
    def _url(self, space, pl, entry):
        return f"/api/espacios/{space.pk}/plantas/{pl.pk}/cosechas/{entry.pk}/"

    def test_owner_deletes(self, logged, harvest_space, tomato):
        entry = HarvestEntry.objects.create(placement=tomato, date=TODAY)
        assert logged.delete(self._url(harvest_space, tomato, entry)).status_code == 200
        assert not tomato.harvests.exists()

    def test_other_user_404(self, logged, other_user, tomato):
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        pl = Placement.objects.create(
            space=foreign, plant=Plant.objects.get(slug="tomate"), x_cm=40, y_cm=40
        )
        entry = HarvestEntry.objects.create(placement=pl, date=TODAY)
        assert logged.delete(self._url(foreign, pl, entry)).status_code == 404
        assert pl.harvests.exists()

    def test_wrong_space_404(self, logged, harvest_space, tomato):
        foreign = Space.objects.create(
            user=harvest_space.user,
            kind=Space.Kind.HARVEST,
            name="Otro",
            width_cm=120,
            length_cm=300,
        )
        entry = HarvestEntry.objects.create(placement=tomato, date=TODAY)
        assert logged.delete(self._url(foreign, tomato, entry)).status_code == 404
        assert tomato.harvests.exists()

    def test_placement_delete_cascades(self, harvest_space, tomato):
        HarvestEntry.objects.create(placement=tomato, date=TODAY)
        tomato.delete()
        assert HarvestEntry.objects.count() == 0
