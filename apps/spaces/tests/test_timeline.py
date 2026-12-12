"""Harvest timeline tests (H2): window math at the boundaries, the inline
'when did you plant it' ask, the per-space Cosechas summary, and the
Cosecha tab page itself."""

import re
from datetime import date, timedelta

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.spaces import timeline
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
def space(user):
    return Space.objects.create(
        user=user, kind=Space.Kind.HARVEST, name="Cantero", width_cm=120, length_cm=300
    )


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


# tomate: days_to_harvest 70–85 in the seeded catalog.


class TestRowMerging:
    """Distill: one row per crop — duplicate placements of a species merge
    into a single row (summed count, earliest date, every harvest dot)."""

    def test_same_species_merges_with_summed_count(self, space):
        mk_placed(space, "tomate", days_ago=77, count=2)
        mk_placed(space, "tomate", days_ago=50, count=3)
        rows = timeline.timeline_rows(space, TODAY)
        assert len(rows) == 1
        assert rows[0]["count"] == 5

    def test_merged_row_uses_earliest_planted(self, space):
        mk_placed(space, "tomate", days_ago=50)
        mk_placed(space, "tomate", days_ago=77)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["age"] == 77
        assert row["in_window"] is True

    def test_merged_row_collects_all_harvest_dots(self, space):
        p1 = mk_placed(space, "tomate", days_ago=77)
        p2 = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=p1, date=TODAY - timedelta(days=2))
        HarvestEntry.objects.create(placement=p2, date=TODAY - timedelta(days=4))
        row = timeline.timeline_rows(space, TODAY)[0]
        assert len(row["entries"]) == 2
        assert row["harvest_count"] == 2


class TestTimelineRows:
    def test_before_window_not_ready(self, space):
        mk_placed(space, "tomate", days_ago=69)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["in_window"] is False
        assert row["past_window"] is False
        assert row["age"] == 69

    @pytest.mark.parametrize("days_ago", [70, 77, 85])
    def test_inside_window_boundaries(self, space, days_ago):
        """Ready from the earliest harvest day up to and including the
        latest one (catalog min/max are both inclusive)."""
        mk_placed(space, "tomate", days_ago=days_ago)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["in_window"] is True
        assert row["past_window"] is False

    def test_past_window(self, space):
        mk_placed(space, "tomate", days_ago=86)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["in_window"] is False
        assert row["past_window"] is True

    def test_today_position_clamps_at_bar_end(self, space):
        mk_placed(space, "tomate", days_ago=200)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["today_pct"] == 100

    def test_planted_today_is_day_zero(self, space):
        mk_placed(space, "tomate", days_ago=0)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["age"] == 0
        assert row["today_pct"] == 0

    def test_missing_planted_at_asks_instead_of_guessing(self, space):
        mk_placed(space, "tomate", days_ago=None)
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["ask_date"] is True
        assert row["in_window"] is False
        assert "today_pct" not in row

    def test_no_catalog_estimate_is_honest(self, space, user):
        plant = Plant.objects.create(
            name="Rara",
            scientific_name="Rara test",
            kind="harvest",
            family="Testaceae",
            height_cm_min=10,
            height_cm_max=20,
            spread_x_cm_min=10,
            spread_x_cm_max=20,
            spread_y_cm_min=10,
            spread_y_cm_max=20,
            spacing_cm=20,
            sun="full",
            water=5,
            ph_min=6.0,
            ph_max=7.0,
            lifecycle="annual",
            rarity=1,
            color="#336633",
        )
        Placement.objects.create(
            space=space,
            plant=plant,
            x_cm=40,
            y_cm=40,
            planted_at=TODAY - timedelta(days=30),
        )
        row = timeline.timeline_rows(space, TODAY)[0]
        assert row["no_estimate"] is True
        assert row["in_window"] is False

    def test_logged_harvests_become_dots(self, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY - timedelta(days=7))
        row = timeline.timeline_rows(space, TODAY)[0]
        assert len(row["entries"]) == 1
        # day 70 of 85 → 70/85 of the track
        assert row["entries"][0]["pct"] == pytest.approx(70 / 85 * 100)

    def test_ready_rows_sort_first(self, space):
        mk_placed(space, "cebolla", days_ago=30)  # 100–120 días: far off
        mk_placed(space, "tomate", days_ago=77)  # inside its window
        rows = timeline.timeline_rows(space, TODAY)
        assert rows[0]["name"] == "Tomate"
        assert rows[0]["in_window"] is True


class TestSeasonStart:
    @pytest.mark.parametrize(
        ("day", "expected"),
        [
            (date(2026, 12, 10), date(2026, 12, 1)),
            (date(2027, 1, 15), date(2026, 12, 1)),
            (date(2027, 2, 28), date(2026, 12, 1)),
            (date(2027, 3, 3), date(2027, 3, 1)),
            (date(2027, 5, 31), date(2027, 3, 1)),
            (date(2027, 6, 1), date(2027, 6, 1)),
            (date(2027, 8, 20), date(2027, 6, 1)),
            (date(2027, 9, 2), date(2027, 9, 1)),
            (date(2027, 11, 30), date(2027, 9, 1)),
        ],
    )
    def test_southern_seasons(self, day, expected):
        assert timeline.season_start(day) == expected


class TestSummary:
    def test_totals_per_species_and_unit(self, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY, amount=2, unit="kg")
        HarvestEntry.objects.create(placement=pl, date=TODAY, amount=1.5, unit="kg")
        HarvestEntry.objects.create(placement=pl, date=TODAY, amount=4, unit="atados")
        summary = timeline.harvest_summary(space, TODAY)
        assert len(summary) == 1
        parts = summary[0]["parts"]
        assert "3,5 kg" in parts
        assert "4 atados" in parts

    def test_old_season_entries_excluded(self, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY, amount=2, unit="kg")
        HarvestEntry.objects.create(
            placement=pl,
            date=timeline.season_start(TODAY) - timedelta(days=1),
            amount=9,
            unit="kg",
        )
        summary = timeline.harvest_summary(space, TODAY)
        assert "2 kg" in summary[0]["parts"]

    def test_amountless_entries_counted(self, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY)
        summary = timeline.harvest_summary(space, TODAY)
        assert summary[0]["uncounted"] == 1

    def test_empty_space_has_no_summary(self, space):
        assert timeline.harvest_summary(space, TODAY) == []


class TestCosechaPage:
    @pytest.fixture
    def logged(self, client, user):
        client.force_login(user)
        return client

    def test_timeline_section_on_harvest_tab(self, logged, space):
        mk_placed(space, "tomate", days_ago=77)
        html = logged.get("/cosecha/").content.decode()
        assert "Calendario de cosecha" in html
        assert "Lista para cosechar" in html
        assert "Tomate" in html

    def test_garden_tab_has_no_timeline(self, logged, user):
        Space.objects.create(
            user=user, kind=Space.Kind.GARDEN, name="Frente", width_cm=400, length_cm=600
        )
        html = logged.get("/jardin/").content.decode()
        assert "Calendario de cosecha" not in html

    def test_missing_date_renders_inline_ask(self, logged, space):
        mk_placed(space, "tomate", days_ago=None)
        html = logged.get("/cosecha/").content.decode()
        assert "uándo la plantaste" in html
        assert 'name="date"' in html

    def test_summary_rendered_with_totals(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY, amount=2, unit="kg")
        html = logged.get("/cosecha/").content.decode()
        assert "Cosechas" in html
        assert "2 kg" in html or "2,0 kg" in html or "2 kg" in html.replace(",", ".")

    def test_other_users_space_not_listed(self, logged, other_user):
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        mk_placed(foreign, "tomate", days_ago=77)
        html = logged.get("/cosecha/").content.decode()
        assert "Ajena" not in html

    def test_percent_styles_are_not_localized(self, logged, space):
        """es-AR renders decimals with commas ('83,5'), which is invalid
        inside a CSS style attribute — inline percentages must always use
        dots (regression: floatformat localized them and every bar/dot
        silently collapsed)."""
        pl = mk_placed(space, "tomate", days_ago=77)
        HarvestEntry.objects.create(placement=pl, date=TODAY - timedelta(days=2))
        html = logged.get("/cosecha/").content.decode()
        assert not re.search(r'style="[^"]*,\d', html)
        assert re.search(r'class="tl-dot" style="left:\d+\.\d%"', html)


class TestSetPlanted:
    @pytest.fixture
    def logged(self, client, user):
        client.force_login(user)
        return client

    def test_sets_planted_at_and_redirects(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(
            f"/espacios/{space.pk}/plantas/{pl.pk}/sembrada/",
            {"date": "2026-10-01"},
        )
        assert response.status_code == 302
        pl.refresh_from_db()
        assert pl.planted_at == date(2026, 10, 1)

    def test_other_users_placement_404(self, logged, other_user, space):
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        pl = mk_placed(foreign, "tomate", days_ago=None)
        assert (
            logged.post(
                f"/espacios/{foreign.pk}/plantas/{pl.pk}/sembrada/", {"date": "2026-10-01"}
            ).status_code
            == 404
        )
        pl.refresh_from_db()
        assert pl.planted_at is None

    def test_future_date_rejected(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(
            f"/espacios/{space.pk}/plantas/{pl.pk}/sembrada/",
            {"date": (TODAY + timedelta(days=3)).isoformat()},
        )
        assert response.status_code == 400
        pl.refresh_from_db()
        assert pl.planted_at is None

    def test_bad_date_rejected(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        assert (
            logged.post(
                f"/espacios/{space.pk}/plantas/{pl.pk}/sembrada/", {"date": "primavera"}
            ).status_code
            == 400
        )

    def test_anonymous_redirected(self, client, space):
        pl = mk_placed(space, "tomate", days_ago=None)
        assert (
            client.post(
                f"/espacios/{space.pk}/plantas/{pl.pk}/sembrada/", {"date": "2026-10-01"}
            ).status_code
            == 302
        )
        pl.refresh_from_db()
        assert pl.planted_at is None
