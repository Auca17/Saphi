"""demo-v5 (T3, S3 / S5 fix 2): the plan says a plant is small now and when
it reaches the adult size it is drawn at, and the plant sheet shows its
toxicity (S5 fix 5)."""

from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces.growth import growth_outlook
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db

TODAY = date(2026, 12, 10)


def ago(days):
    return TODAY - timedelta(days=days)


def plant(slug):
    return Plant.objects.get(slug=slug)


def outlook(slug, planted):
    return growth_outlook(plant(slug), planted, today=TODAY)


class TestCrops:
    def test_young_crop_counts_down_to_its_first_harvest_day(self):
        o = outlook("tomate", ago(20))  # days 70-85
        assert o["label"] == "Hoy chico → adulto en ~50 días"
        assert o["now"] == pytest.approx(20 / 70)

    def test_feminine(self):
        assert outlook("lechuga", ago(5))["label"] == "Hoy chica → adulta en ~40 días"

    def test_one_day_left_is_singular(self):
        assert outlook("rabanito", ago(24))["label"] == "Hoy chico → adulto en ~1 día"

    def test_grown(self):
        o = outlook("tomate", ago(70))
        assert o == {"now": 1.0, "label": "Ya está adulto"}

    def test_no_sowing_date_says_how_long_it_takes(self):
        o = outlook("tomate", None)
        assert o == {"now": None, "label": "Llega a este tamaño unos 70 días después de sembrarlo."}
        assert outlook("lechuga", None)["label"].endswith("de sembrarla.")


class TestTrees:
    def test_young_tree_counts_years(self):
        o = outlook("nogal", ago(730))  # 15 years to adult
        assert o["label"] == "Hoy chico → adulto en ~13 años"
        assert o["now"] == pytest.approx(730 / (15 * 365))

    def test_last_year_is_singular(self):
        assert outlook("durazno", ago(int(4.5 * 365)))["label"] == "Hoy chico → adulto en ~1 año"

    def test_no_planting_date(self):
        assert outlook("higuera", None) == {
            "now": None,
            "label": "Tarda unos 5 años en llegar a este tamaño.",
        }


class TestOtherPlants:
    def test_perennial_uses_the_growth_stage_threshold(self):
        # same 180-day "madurez" threshold as growth_stage
        assert outlook("lavanda", ago(30))["label"] == "Hoy chica → adulta en ~150 días"

    def test_no_date_no_data_says_nothing(self):
        assert outlook("lavanda", None) is None


@pytest.fixture
def auth(client):
    user = get_user_model().objects.create_user("ana@example.com")
    client.force_login(user)
    client.user = user
    return client


def _space(user, kind="harvest"):
    return Space.objects.create(user=user, name="Huerta", kind=kind, width_cm=400, length_cm=600)


class TestPayloads:
    def test_plan_gets_the_grow_fraction_of_young_plants(self, auth):
        sp = _space(auth.user)
        today = timezone.localdate()
        young = Placement.objects.create(
            space=sp, plant=plant("tomate"), x_cm=100, y_cm=100, planted_at=today - timedelta(14)
        )
        undated = Placement.objects.create(space=sp, plant=plant("tomate"), x_cm=300, y_cm=400)
        data = auth.get(reverse("api-space", args=[sp.pk])).json()
        grow = {p["uid"]: p["grow"] for p in data["plants"]}
        assert grow[young.pk] == pytest.approx(0.2)
        assert grow[undated.pk] is None

    def test_sheet_carries_the_growth_line(self, auth):
        sp = _space(auth.user)
        pl = Placement.objects.create(
            space=sp,
            plant=plant("lechuga"),
            x_cm=100,
            y_cm=100,
            planted_at=timezone.localdate() - timedelta(5),
        )
        data = auth.get(reverse("api-placement-sheet", args=[sp.pk, pl.pk])).json()
        assert data["growth"] == "Hoy chica → adulta en ~40 días"

    def test_sheet_shows_toxicity(self, auth):
        sp = _space(auth.user)
        pl = Placement.objects.create(space=sp, plant=plant("durazno"), x_cm=200, y_cm=300)
        data = auth.get(reverse("api-placement-sheet", args=[sp.pk, pl.pk])).json()
        # demo-v5 S8: a fruit tree names its toxic part without the label
        assert data["plant"]["toxic_label"] == ""
        assert "carozo" in data["plant"]["toxicity_note"]

    def test_safe_plant_sheet_has_no_toxicity(self, auth):
        sp = _space(auth.user)
        pl = Placement.objects.create(space=sp, plant=plant("lechuga"), x_cm=100, y_cm=100)
        data = auth.get(reverse("api-placement-sheet", args=[sp.pk, pl.pk])).json()
        assert data["plant"]["toxic_label"] == "" and data["plant"]["toxicity_note"] == ""

    def test_fruit_tree_over_a_crop_does_not_cry_toxic(self, auth):
        # demo-v5 S8: a peach is food; only labelled toxic trees warn
        sp = _space(auth.user)
        Placement.objects.create(space=sp, plant=plant("durazno"), x_cm=200, y_cm=300)
        Placement.objects.create(space=sp, plant=plant("lechuga"), x_cm=260, y_cm=300)
        data = auth.get(reverse("api-space", args=[sp.pk])).json()
        assert not [i for i in data["issues"] if i["kind"] == "toxic_overhang"]
