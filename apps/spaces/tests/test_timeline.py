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

    def test_missing_dates_are_asked_once_in_a_notice(self, logged, space):
        a = mk_placed(space, "tomate", days_ago=None)
        b = mk_placed(space, "lechuga", days_ago=None)
        html = logged.get("/cosecha/").content.decode()
        assert "Faltan 2 fechas de siembra" in html
        assert html.count("uándo la plantaste") == 1
        assert f'name="date-{a.pk}"' in html and f'name="date-{b.pk}"' in html
        assert "acá vas a ver cuándo se cosecha" in html  # nothing dated to draw yet
        assert 'class="cal-bar' not in html

    def test_next_harvest_comes_first(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        html = logged.get("/cosecha/").content.decode()
        assert html.index("Lo próximo a cosechar") < html.index("Calendario de cosecha")
        assert f"/espacios/{space.pk}/?planta={pl.pk}" in html
        assert "fechas de siembra" not in html

    def test_space_says_how_it_is(self, logged, space):
        assert "Todavía sin plantas" in logged.get("/cosecha/").content.decode()
        mk_placed(space, "tomate", days_ago=10)
        assert "Todo en orden" in logged.get("/cosecha/").content.decode()
        mk_placed(space, "tomate", days_ago=10)  # same spot: they crowd each other
        assert "para revisar" in logged.get("/cosecha/").content.decode()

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


class TestNextHarvests:
    @staticmethod
    def row(name, left, past=False):
        return {
            "name": name,
            "days_left": left,
            "in_window": left == 0 and not past,
            "past_window": past,
            "planted": TODAY - timedelta(days=50),
            "days_min": 50 + left,
        }

    def test_ready_first_then_soonest_across_spaces(self):
        a = {"space": "A", "rows": [self.row("far", 40), self.row("ready", 0)]}
        b = {"space": "B", "rows": [self.row("soon", 3), self.row("gone", 0, past=True)]}
        found = timeline.next_harvests([a, b])
        assert [(r["name"], r["space"]) for r in found] == [
            ("ready", "A"),
            ("soon", "B"),
            ("far", "A"),
        ]
        assert found[1]["ready_on"] == TODAY + timedelta(days=3)

    def test_limit_and_rows_without_estimate(self):
        rows = [self.row(str(i), i + 1) for i in range(5)] + [{"name": "x", "no_estimate": True}]
        assert len(timeline.next_harvests([{"space": "A", "rows": rows}])) == 3


class TestPlantedDates:
    URL = "/cosecha/fechas/"

    @pytest.fixture
    def logged(self, client, user):
        client.force_login(user)
        return client

    def test_saves_filled_rows_and_skips_blanks(self, logged, space):
        a, b = (mk_placed(space, s, days_ago=None) for s in ("tomate", "lechuga"))
        response = logged.post(self.URL, {f"date-{a.pk}": "2026-10-01", f"date-{b.pk}": ""})
        assert response.status_code == 302 and response.url == "/cosecha/"
        a.refresh_from_db()
        b.refresh_from_db()
        assert a.planted_at == date(2026, 10, 1)
        assert b.planted_at is None

    def test_one_day_fills_the_blank_rows(self, logged, space, other_user):
        a, b = (mk_placed(space, s, days_ago=None) for s in ("tomate", "lechuga"))
        logged.post(
            self.URL,
            {"same": "2026-09-15", f"date-{a.pk}": "2026-10-01", f"date-{b.pk}": ""},
        )
        a.refresh_from_db()
        b.refresh_from_db()
        assert (a.planted_at, b.planted_at) == (date(2026, 10, 1), date(2026, 9, 15))

    def test_a_bad_shared_day_saves_nothing(self, logged, space):
        a = mk_placed(space, "tomate", days_ago=None)
        response = logged.post(self.URL, {"same": "ayer", f"date-{a.pk}": ""})
        assert response.status_code == 400
        a.refresh_from_db()
        assert a.planted_at is None

    def test_the_date_is_asked_once_not_on_every_row(self, logged, space):
        for s in ("tomate", "lechuga"):
            mk_placed(space, s, days_ago=None)
        html = logged.get("/cosecha/").content.decode()
        assert "Faltan 2 fechas de siembra" in html and "Falta la fecha de siembra" not in html
        assert 'id="fechas" open' not in html
        assert 'id="fechas" open' in logged.get("/cosecha/?fechas=1").content.decode()

    def test_an_empty_calendar_has_no_today_line(self, logged, space):
        mk_placed(space, "tomate", days_ago=None)
        assert 'class="cal-today' not in logged.get("/cosecha/").content.decode()
        Placement.objects.update(planted_at=TODAY - timedelta(days=60))
        assert 'class="cal-today' in logged.get("/cosecha/").content.decode()

    @pytest.mark.parametrize(
        "bad", ["primavera", "2026-02-31", (TODAY + timedelta(days=1)).isoformat()]
    )
    def test_one_bad_date_saves_nothing(self, logged, space, bad):
        a, b = (mk_placed(space, s, days_ago=None) for s in ("tomate", "lechuga"))
        response = logged.post(self.URL, {f"date-{a.pk}": "2026-10-01", f"date-{b.pk}": bad})
        assert response.status_code == 400
        a.refresh_from_db()
        assert a.planted_at is None

    def test_other_users_plants_are_untouched(self, logged, other_user):
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        pl = mk_placed(foreign, "tomate", days_ago=None)
        logged.post(self.URL, {f"date-{pl.pk}": "2026-10-01"})
        pl.refresh_from_db()
        assert pl.planted_at is None

    def test_needs_post_and_login(self, client, logged):
        assert logged.get(self.URL).status_code == 405
        client.logout()
        response = client.post(self.URL)
        assert response.status_code == 302 and response.url.startswith("/entrar")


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


class TestCalendar:
    START = date(2027, 1, 1)

    def bars(self, *rows, today=date(2027, 1, 10)):
        cal = timeline.harvest_calendar([{"space": "S", "rows": list(rows)}], self.START, today)
        return cal, cal["bars"]

    @staticmethod
    def row(name, planted, dmin, dmax):
        return {
            "name": name,
            "planted": planted,
            "days_min": dmin,
            "days_max": dmax,
            "days_left": 1,
        }

    def test_bar_spans_the_real_harvest_window(self):
        cal, bars = self.bars(self.row("a", date(2026, 12, 2), 60, 89))
        # opens Jan 31, last day Mar 1; the calendar is Jan 1 - Mar 31 (90 days)
        assert bars[0]["opens"] == date(2027, 1, 31)
        assert bars[0]["closes"] == date(2027, 3, 1)
        assert bars[0]["left"] == pytest.approx(30 / 90 * 100)
        assert bars[0]["width"] == pytest.approx(30 / 90 * 100)
        assert cal["today"] == pytest.approx(10.0)
        assert [m["first"].month for m in cal["months"]] == [1, 2, 3]

    def test_windows_are_clipped_and_outsiders_dropped(self):
        _cal, bars = self.bars(
            self.row("past", date(2026, 1, 1), 10, 20),
            self.row("later", date(2027, 3, 1), 60, 90),
            self.row("across", date(2026, 12, 1), 10, 400),
            {"name": "undated", "ask_date": True},
        )
        assert [b["name"] for b in bars] == ["across"]
        assert bars[0]["cut_start"] and bars[0]["cut_end"]
        assert (bars[0]["left"], bars[0]["width"]) == (0, 100)

    def test_today_only_shows_inside_the_months(self):
        cal, _bars = self.bars(today=date(2026, 12, 31))
        assert cal["today"] is None

    def test_add_months_crosses_years(self):
        assert timeline.add_months(date(2026, 12, 1), 1) == date(2027, 1, 1)
        assert timeline.add_months(date(2027, 1, 1), -1) == date(2026, 12, 1)

    @pytest.mark.parametrize("desde", ["", "nada", "2027-13", "1900-01", "9999-12"])
    def test_any_start_answers(self, client, user, space, desde):
        mk_placed(space, "tomate", days_ago=77)
        client.force_login(user)
        response = client.get("/cosecha/", {"desde": desde})
        assert response.status_code == 200
        assert abs((response.context["calendar"]["prev"] - TODAY).days) < 430


class TestHarvestNote:
    URL = "/cosecha/anotar/"

    @pytest.fixture
    def logged(self, client, user):
        client.force_login(user)
        return client

    def test_saves_the_entry_and_shows_it(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        response = logged.post(
            self.URL, {"crop": pl.pk, "amount": "1,5", "unit": "kg", "date": TODAY.isoformat()}
        )
        assert response.status_code == 302 and response.url == "/cosecha/"
        entry = pl.harvests.get()
        assert (float(entry.amount), entry.unit, entry.date) == (1.5, "kg", TODAY)
        html = logged.get("/cosecha/").content.decode()
        assert "1,5 kg" in html
        # one month alone compares nothing; the second one brings the chart
        assert "Cosechas por mes" not in html
        before = TODAY.replace(day=1) - timedelta(days=1)
        logged.post(self.URL, {"crop": pl.pk, "amount": "", "unit": "kg", "date": before})
        assert "Cosechas por mes" in logged.get("/cosecha/").content.decode()

    def test_amount_is_optional(self, logged, space):
        pl = mk_placed(space, "tomate", days_ago=77)
        logged.post(self.URL, {"crop": pl.pk, "amount": "", "unit": "unidades", "date": ""})
        assert pl.harvests.get().amount is None

    @pytest.mark.parametrize(
        "bad",
        [
            {"amount": "mucho"},
            {"amount": "-1"},
            {"amount": "nan"},
            {"amount": "inf"},
            {"date": "2026-02-31"},
            {"date": (TODAY + timedelta(days=1)).isoformat()},
            {"crop": "x"},
            {"crop": ""},
        ],
    )
    def test_bad_values_come_back_in_the_open_form(self, logged, space, bad):
        pl = mk_placed(space, "tomate", days_ago=77)
        response = logged.post(self.URL, {"crop": pl.pk, "amount": "1", "unit": "kg", **bad})
        assert response.status_code == 400
        html = response.content.decode()
        assert '<details class="note-box" open' in html and 'aria-invalid="true"' in html
        assert not HarvestEntry.objects.exists()

    def test_only_own_harvest_plants(self, logged, user, other_user):
        foreign = Space.objects.create(
            user=other_user, kind=Space.Kind.HARVEST, name="Ajena", width_cm=120, length_cm=300
        )
        garden = Space.objects.create(
            user=user, kind=Space.Kind.GARDEN, name="Frente", width_cm=400, length_cm=600
        )
        for space in (foreign, garden):
            pl = mk_placed(space, "tomate", days_ago=77)
            assert logged.post(self.URL, {"crop": pl.pk, "unit": "kg"}).status_code == 400
        assert not HarvestEntry.objects.exists()


class TestCalendarBars:
    """The growing line, the bar's color and the day marks."""

    def bar(self, space, today, days_ago):
        Placement.objects.create(
            space=space,
            plant=Plant.objects.get(slug="tomate"),
            x_cm=40,
            y_cm=40,
            planted_at=today - timedelta(days=days_ago),
        )
        rows = timeline.timeline_rows(space, today)
        cal = timeline.harvest_calendar(
            [{"space": space, "rows": rows}], today.replace(day=1), today
        )
        return cal["bars"][0]

    @pytest.mark.parametrize(
        "days_ago,tone", [(77, "ready"), (50, "soon"), (10, "later"), (90, "past")]
    )
    def test_tone(self, space, days_ago, tone):
        assert self.bar(space, date(2026, 12, 20), days_ago)["tone"] == tone

    def test_the_line_runs_from_planting_to_the_first_harvest(self, space):
        bar = self.bar(space, date(2026, 12, 20), 10)
        assert bar["grow_left"] == pytest.approx(9 / 90 * 100, abs=0.2)
        assert bar["grow_left"] + bar["grow_width"] == pytest.approx(bar["left"], abs=0.2)

    def test_ticks_on_the_10th_and_20th(self):
        cal = timeline.harvest_calendar([], date(2026, 12, 1), date(2026, 12, 20))
        assert [t["day"] for t in cal["ticks"]] == [10, 20] * 3
        lefts = [t["left"] for t in cal["ticks"]]
        assert lefts == sorted(lefts) and 0 < lefts[0] and lefts[-1] < 100
