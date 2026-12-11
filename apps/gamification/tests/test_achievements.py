"""Achievement chain tests (M5): every rule at its tier boundaries.

Tiers are Bronce / Plata / Oro at the prototype's thresholds. Progress is
always real server-side data. Chains whose counter has no code path yet
(sun-study photo analyses) are not listed at all — see
TestEveryListedChainIsEarnable.
"""

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.gamification import services
from apps.spaces.models import HarvestEntry, Space
from apps.weather.models import PrecautionDone

from .conftest import backdate, mk_plant, mk_space

pytestmark = pytest.mark.django_db


def chains(user):
    return {c.key: c for c in services.achievement_chains(user)}


def mk_extra_plants(n, prefix="Extra", **kw):
    """Create filler catalog species (the seed has 23; tests need up to 30+)."""
    made = []
    for i in range(n):
        made.append(
            Plant.objects.create(
                name=f"{prefix} {i}",
                scientific_name=f"Extra{prefix.lower()} {i}",
                kind="garden",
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
                ph_max=8.0,
                lifecycle="annual",
                rarity=1,
                color="#336633",
                **kw,
            )
        )
    return made


def plant_n_species(user, n):
    """Place n distinct species spread across a big space."""
    space = mk_space(user, w=900, length=900)
    plants = list(Plant.objects.all()[:n])
    missing = n - len(plants)
    if missing > 0:
        plants += mk_extra_plants(missing)
    for i, p in enumerate(plants):
        mk_plant(space, None, plant=p, x=20 + (i % 6) * 30, y=20 + (i // 6) * 30)
    return space


class TestColeccionista:
    @pytest.mark.parametrize(
        ("species", "tier"),
        [(0, 0), (4, 0), (5, 1), (14, 1), (15, 2), (29, 2), (30, 3)],
    )
    def test_boundaries(self, user, species, tier):
        if species:
            plant_n_species(user, species)
        c = chains(user)["coleccionista"]
        assert c.value == species
        assert c.tier == tier

    def test_next_and_progress(self, user):
        plant_n_species(user, 3)
        c = chains(user)["coleccionista"]
        assert c.next == 5
        assert c.pct == pytest.approx(3 / 5)


class TestStreak:
    """The 'semanas seguidas' signal: consecutive weeks with activity."""

    def test_no_activity(self, user):
        assert services.activity_streak_weeks(user) == 0

    def test_activity_this_week(self, user):
        mk_space(user)
        assert services.activity_streak_weeks(user) == 1

    def test_consecutive_weeks(self, user):
        today = timezone.localdate()
        monday = today - timezone.timedelta(days=today.weekday())
        space = mk_space(user)
        # one placement each of the two previous weeks
        mk_plant(space, "lavanda", days_ago=(today - (monday - timezone.timedelta(days=7))).days)
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-01")
        backdate(
            PrecautionDone.objects.get(user=user),
            (today - (monday - timezone.timedelta(days=14))).days,
        )
        assert services.activity_streak_weeks(user) == 3

    def test_gap_breaks_the_streak(self, user):
        today = timezone.localdate()
        monday = today - timezone.timedelta(days=today.weekday())
        mk_space(user)  # activity this week
        old = mk_space(user, name="Viejo")
        backdate(old, (today - (monday - timezone.timedelta(days=21))).days)  # 3 weeks ago
        assert services.activity_streak_weeks(user) == 1

    def test_last_week_activity_keeps_streak_alive(self, user):
        """No activity yet this week still counts when last week was active."""
        today = timezone.localdate()
        monday = today - timezone.timedelta(days=today.weekday())
        mk_space(user, days_ago=(today - (monday - timezone.timedelta(days=7))).days)
        assert services.activity_streak_weeks(user) == 1


class TestConstancia:
    @pytest.mark.parametrize(
        ("weeks", "tier"), [(0, 0), (3, 0), (4, 1), (11, 1), (12, 2), (25, 2), (26, 3)]
    )
    def test_boundaries(self, user, weeks, tier, monkeypatch):
        monkeypatch.setattr(services, "activity_streak_weeks", lambda u, today=None: weeks)
        assert chains(user)["constancia"].value == weeks
        assert chains(user)["constancia"].tier == tier


class TestBuenosVecinos:
    def _clean_space(self, user, name="Sano"):
        """Three well-spaced, non-invasive plants: zero issues expected."""
        space = mk_space(user, name=name)
        mk_plant(space, "lavanda", x=100, y=100)
        mk_plant(space, "romero", x=300, y=100)
        mk_plant(space, "flechilla", x=200, y=400)
        return space

    def test_clean_space_counts(self, user):
        self._clean_space(user)
        c = chains(user)["buenos-vecinos"]
        assert c.value == 1
        assert c.tier == 1

    def test_space_with_issues_does_not_count(self, user):
        space = self._clean_space(user)
        # invasive_ar always raises a critical warning, anywhere in the space
        mk_plant(space, "acacia-negra", x=200, y=500)
        assert chains(user)["buenos-vecinos"].value == 0

    def test_space_under_three_plants_does_not_count(self, user):
        space = mk_space(user)
        mk_plant(space, "lavanda", x=100, y=100)
        mk_plant(space, "romero", x=300, y=100)
        assert chains(user)["buenos-vecinos"].value == 0

    @pytest.mark.parametrize(("clean", "tier"), [(0, 0), (1, 1), (2, 1), (3, 2), (4, 2), (5, 3)])
    def test_boundaries(self, user, clean, tier):
        for i in range(clean):
            self._clean_space(user, name=f"Sano {i}")
        c = chains(user)["buenos-vecinos"]
        assert c.value == clean
        assert c.tier == tier


class TestPolinizadores:
    POLLINATORS = ["lavanda", "agapanto", "salvia-mexicana", "mburucuya", "ceibo"]

    @pytest.mark.parametrize(("n", "tier"), [(0, 0), (2, 0), (3, 1), (4, 1), (5, 2), (8, 3)])
    def test_boundaries(self, user, n, tier):
        space = mk_space(user, w=900, length=900)
        slugs = self.POLLINATORS[:n]
        if n > len(slugs):
            for extra in mk_extra_plants(n - len(slugs), "Pol", pollinator=True):
                slugs.append(extra.slug)
        for i, slug in enumerate(slugs):
            mk_plant(space, slug, x=20 + (i % 4) * 40, y=20 + (i // 4) * 40)
        c = chains(user)["polinizadores"]
        assert c.value == n
        assert c.tier == tier

    def test_counts_the_best_space_not_the_total(self, user):
        """Four pollinator species split 2/2 across spaces is still '2'."""
        a = mk_space(user, name="A")
        mk_plant(a, "lavanda", x=100, y=100)
        mk_plant(a, "agapanto", x=300, y=100)
        b = mk_space(user, name="B")
        mk_plant(b, "salvia-mexicana", x=100, y=100)
        mk_plant(b, "mburucuya", x=300, y=100)
        assert chains(user)["polinizadores"].value == 2

    def test_potted_pollinators_count(self, user):
        space = mk_space(user)
        for i, slug in enumerate(self.POLLINATORS[:3]):
            mk_plant(space, slug, x=50 + i * 100, y=100, pot_diameter_cm=30)
        assert chains(user)["polinizadores"].value == 3


class TestPrevisorClima:
    @pytest.mark.parametrize(("done", "tier"), [(0, 0), (1, 1), (9, 1), (10, 2), (24, 2), (25, 3)])
    def test_boundaries(self, user, done, tier):
        for i in range(done):
            PrecautionDone.objects.create(user=user, key=f"granizo-2026-01-{i + 1:02d}")
        c = chains(user)["previsor-clima"]
        assert c.value == done
        assert c.tier == tier


class TestCosechador:
    """Harvest logs: the chain counted once harvest logging shipped."""

    def _log(self, user, n):
        space = mk_space(user, kind=Space.Kind.HARVEST, name="Huerta")
        pl = mk_plant(space, "tomate")
        for _ in range(n):
            HarvestEntry.objects.create(placement=pl, date=timezone.localdate())

    @pytest.mark.parametrize(
        ("logged", "tier"), [(0, 0), (1, 1), (9, 1), (10, 2), (49, 2), (50, 3)]
    )
    def test_boundaries(self, user, logged, tier):
        if logged:
            self._log(user, logged)
        c = chains(user)["cosechador"]
        assert c.value == logged
        assert c.tier == tier

    def test_other_users_harvests_do_not_count(self, user, other_user):
        foreign = mk_space(other_user, kind=Space.Kind.HARVEST)
        HarvestEntry.objects.create(
            placement=mk_plant(foreign, "tomate"), date=timezone.localdate()
        )
        assert chains(user)["cosechador"].value == 0


class TestEveryListedChainIsEarnable:
    """No impossible achievements: every listed chain must have at least
    one real code path that can increase its counter. 'Lector de sol'
    (sun-study photos) has none yet, so it is not listed — see
    docs/profile.md 'Future chains'."""

    def test_rich_activity_raises_every_chain(self, user):
        space = mk_space(user)
        # 5 species in one clean space, 3 of them pollinators
        for slug, (x, y) in zip(
            ("lavanda", "romero", "flechilla", "agapanto", "salvia-mexicana"),
            ((100, 100), (300, 100), (200, 400), (60, 300), (340, 480)),
            strict=True,
        ):
            mk_plant(space, slug, x=x, y=y)
        PrecautionDone.objects.create(user=user, key="granizo-2026-12-10")
        huerta = mk_space(user, kind=Space.Kind.HARVEST, name="Huerta")
        HarvestEntry.objects.create(placement=mk_plant(huerta, "tomate"), date=timezone.localdate())
        for chain in services.achievement_chains(user):
            assert chain.value >= 1, f"{chain.key} has no way to earn progress"


class TestChainShape:
    def test_only_earnable_chains_exist(self, user):
        keys = {c.key for c in services.achievement_chains(user)}
        assert keys == {
            "coleccionista",
            "constancia",
            "buenos-vecinos",
            "polinizadores",
            "previsor-clima",
            "cosechador",
        }

    def test_unearnable_chains_are_not_listed(self, user):
        keys = {c.key for c in services.achievement_chains(user)}
        assert "lector-sol" not in keys

    def test_sorted_closest_to_next_tier_first(self, user):
        plant_n_species(user, 4)  # 4/5 collector is the closest to a tier
        ordered = services.achievement_chains(user)
        assert ordered[0].key == "coleccionista"
