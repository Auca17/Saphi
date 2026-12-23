"""O1/O2/O5: prefill, friendly size presets, plant suggestions, first space."""

import pytest
from django.utils import timezone

from apps.catalog.models import Plant
from apps.onboarding import services
from apps.onboarding.models import FunnelEvent
from apps.waitlist.models import Signup, Zone
from saphi_rules import Footprint, gap_between

pytestmark = pytest.mark.django_db

TODAY_MONTH = timezone.localdate().month


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("nueva@example.com")


def mk_plant(slug, *, kind="garden", sx=40, sy=40, months=(), sun="full", invasive_ar=False):
    return Plant.objects.create(
        name=slug.replace("-", " ").title(),
        slug=slug,
        scientific_name=f"Testus {slug}",
        family="Testaceae",
        kind=kind,
        height_cm_min=sx,
        height_cm_max=sx,
        spread_x_cm_min=sx,
        spread_x_cm_max=sx,
        spread_y_cm_min=sy,
        spread_y_cm_max=sy,
        spacing_cm=sx,
        sun=sun,
        water=5,
        ph_min="6.0",
        ph_max="7.5",
        lifecycle="annual",
        sowing_months=list(months),
        color="#4a7",
        invasive_ar=invasive_ar,
    )


class TestWaitlistSignup:
    def test_matches_the_email_case_insensitively(self, user):
        Signup.objects.create(
            name="Nueva",
            email="NUEVA@example.com",
            zone=Zone.MAIPU,
            space_type=Signup.SpaceType.BALCON,
            source="qr",
            consent_at=timezone.now(),
        )
        found = services.waitlist_signup(user)
        assert found is not None
        assert found.zone == Zone.MAIPU
        assert found.space_type == Signup.SpaceType.BALCON

    def test_returns_none_without_a_signup(self, user):
        assert services.waitlist_signup(user) is None

    def test_does_not_touch_the_signup(self, user):
        signup = Signup.objects.create(
            name="Nueva",
            email="nueva@example.com",
            zone=Zone.CAPITAL,
            space_type=Signup.SpaceType.PATIO,
            source="link",
            consent_at=timezone.now(),
        )
        services.waitlist_signup(user)
        assert Signup.objects.get(pk=signup.pk).created_at == signup.created_at


class TestSpacePresets:
    def test_every_space_type_has_presets(self):
        for space_type in services.SPACE_TYPES:
            assert services.SPACE_PRESETS[space_type]

    def test_presets_are_friendly_labels_with_dims(self):
        for presets in services.SPACE_PRESETS.values():
            for label, w_cm, l_cm in presets:
                assert label
                assert 30 <= w_cm <= 10000 and 30 <= l_cm <= 10000

    def test_balcony_preset_matches_the_spec_example(self):
        labels = [label for label, *_ in services.SPACE_PRESETS["balcon"]]
        assert any("1" in label and "3" in label for label in labels)


class TestSuggestPlants:
    def test_kind_filters_by_space(self):
        mk_plant("t-rosa", kind="garden")
        mk_plant("t-tomate", kind="harvest")
        picks = services.suggest_plants("harvest", 400, 600, month=9, limit=50)
        assert all(p.kind == "harvest" for p in picks)
        assert "t-tomate" in {p.slug for p in picks}
        assert "t-rosa" not in {p.slug for p in picks}

    def test_plants_too_big_for_the_space_are_excluded(self):
        mk_plant("t-arbol", sx=500, sy=500)
        mk_plant("t-chica", sx=30, sy=30)
        picks = services.suggest_plants("garden", 100, 300, month=9, limit=200)
        slugs = {p.slug for p in picks}
        assert "t-chica" in slugs
        assert "t-arbol" not in slugs

    def test_sowing_this_month_ranks_first(self):
        mk_plant("t-estacion", months=[9, 10])
        mk_plant("t-fuera", months=[3])
        picks = services.suggest_plants("garden", 400, 600, month=9, limit=50)
        slugs = [p.slug for p in picks]
        assert slugs.index("t-estacion") < slugs.index("t-fuera")

    def test_easy_plants_come_before_toxic_tender_and_indoor_ones(self):
        picks = services.suggest_plants("garden", 300, 400, month=6, limit=8)
        for p in picks:
            assert not (p.toxic_people or p.toxic_pets), p.slug
            assert "frostTender" not in p.traits and not p.local_fit, p.slug

    def test_invasive_in_argentina_is_never_suggested(self):
        mk_plant("t-acacia", invasive_ar=True)
        mk_plant("t-lavanda")
        picks = services.suggest_plants("garden", 400, 600, month=9, limit=200)
        slugs = {p.slug for p in picks}
        assert "t-lavanda" in slugs
        assert "t-acacia" not in slugs

    def test_rotated_footprint_also_fits(self):
        """A 200×50 plant fits a 100×300 strip when turned 90°."""
        mk_plant("t-alargada", sx=200, sy=50)
        picks = services.suggest_plants("garden", 100, 300, month=9, limit=200)
        assert "t-alargada" in {p.slug for p in picks}


class TestCreateFirstSpace:
    def test_kind_mapping_and_name(self, user):
        mk_plant("t-una")
        space = services.create_first_space(user, "huerta", 400, 600, ["t-una"])
        assert space.kind == "harvest"
        assert space.name
        assert space.width_cm == 400 and space.length_cm == 600

    def test_patio_maps_to_garden(self, user):
        mk_plant("t-una")
        space = services.create_first_space(user, "patio", 400, 600, ["t-una"])
        assert space.kind == "garden"

    def test_three_plants_placed_without_overlaps(self, user):
        slugs = [mk_plant(f"p{i}", sx=60, sy=60).slug for i in range(3)]
        space = services.create_first_space(user, "patio", 300, 400, slugs)
        placed = list(space.placements.all())
        assert len(placed) == 3
        for i, a in enumerate(placed):
            fa = Footprint(a.x_cm, a.y_cm, a.sx, a.sy)
            for b in placed[i + 1 :]:
                assert gap_between(fa, Footprint(b.x_cm, b.y_cm, b.sx, b.sy)) >= 0

    def test_plants_stay_inside_the_space(self, user):
        slugs = [mk_plant(f"p{i}", sx=80, sy=80).slug for i in range(3)]
        space = services.create_first_space(user, "balcon", 100, 400, slugs)
        for pl in space.placements.all():
            assert pl.sx / 2 <= pl.x_cm <= space.width_cm - pl.sx / 2
            assert pl.sy / 2 <= pl.y_cm <= space.length_cm - pl.sy / 2

    def test_suggested_trio_never_warns(self, user):
        """The pre-checked trio must land clean: run every space preset
        through suggest + auto-place and assert the rules engine reports
        no crowding or incompatibility."""
        from apps.spaces.engine import compute_issues

        for space_type, presets in services.SPACE_PRESETS.items():
            for _label, w_cm, l_cm in presets:
                kind = "harvest" if space_type == "huerta" else "garden"
                picks = services.suggest_compatible_plants(kind, w_cm, l_cm, month=TODAY_MONTH)
                slugs = [p.slug for p in picks[:3]]
                if not slugs:
                    continue
                space = services.create_first_space(user, space_type, w_cm, l_cm, slugs)
                issues = compute_issues(space)
                assert not issues, (
                    f"{space_type} {w_cm}x{l_cm}: suggested trio {slugs} "
                    f"triggered {[i['type'] for i in issues]}"
                )
                space.delete()

    def test_unknown_or_too_big_plants_are_skipped(self, user):
        mk_plant("t-gigante", sx=600, sy=600)
        mk_plant("t-chica", sx=50, sy=50)
        space = services.create_first_space(
            user, "patio", 200, 200, ["t-gigante", "t-nada", "t-chica"]
        )
        assert [p.plant.slug for p in space.placements.all()] == ["t-chica"]

    def test_records_first_space_created_once(self, user):
        mk_plant("t-una")
        services.create_first_space(user, "patio", 400, 600, ["t-una"])
        services.create_first_space(user, "patio", 400, 600, ["t-una"])
        assert FunnelEvent.objects.filter(user=user, step="first_space_created").count() == 1
