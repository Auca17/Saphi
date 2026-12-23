"""Signed-in extras of the catalog: saved plants, "Agregar", order and nav."""

import json
import re

import pytest

from apps.catalog.models import Plant, SavedPlant
from apps.gamification.services import export_data
from apps.spaces.models import Placement, Space

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(email="ana@example.com")


@pytest.fixture
def logged(client, user):
    client.force_login(user)
    return client


def mk_space(user, kind="harvest", name="Huerta"):
    return Space.objects.create(user=user, kind=kind, name=name, width_cm=300, length_cm=400)


def slugs(client, **params):
    html = client.get("/catalogo/", params).content.decode()
    return re.findall(r'cat-open" href="/catalogo/([^/"]+)/"', html)


class TestSave:
    URL = "/catalogo/tomate/guardar/"

    def test_needs_login_and_post(self, client, user):
        assert "/entrar/" in client.post(self.URL)["Location"]
        client.force_login(user)
        assert client.get(self.URL).status_code == 405
        assert not SavedPlant.objects.exists()

    def test_toggles(self, logged, user):
        assert logged.post(self.URL)["Location"] == "/catalogo/tomate/"
        assert SavedPlant.objects.get().user == user
        html = logged.post(self.URL, headers={"HX-Request": "true"}).content.decode()
        assert 'aria-pressed="false"' in html and "<html" not in html
        assert not SavedPlant.objects.exists()

    def test_unknown_plant(self, logged):
        assert logged.post("/catalogo/nada/guardar/").status_code == 404

    def test_filter_shows_only_mine(self, logged, user, django_user_model):
        other = django_user_model.objects.create_user(email="otra@example.com")
        SavedPlant.objects.create(user=user, plant=Plant.objects.get(slug="tomate"))
        SavedPlant.objects.create(user=other, plant=Plant.objects.get(slug="lavanda"))
        assert slugs(logged, guardadas="1") == ["tomate"]

    def test_visitors_see_no_personal_controls(self, client):
        html = client.get("/catalogo/", {"guardadas": "1"}).content.decode()
        assert len(slugs(client, guardadas="1")) == Plant.objects.count()
        assert "/guardar/" not in html and 'name="guardadas"' not in html
        assert "/guardar/" not in client.get("/catalogo/tomate/").content.decode()

    def test_goes_in_the_data_export(self, user):
        SavedPlant.objects.create(user=user, plant=Plant.objects.get(slug="tomate"))
        saved = json.loads(json.dumps(export_data(user)))["saved_plants"]
        assert [s["plant"] for s in saved] == ["Tomate"]


class TestAdd:
    URL = "/catalogo/tomate/agregar/"

    def test_visitor_signs_in_first(self, client):
        assert client.get(self.URL)["Location"] == f"/entrar/?next={self.URL}"

    def test_single_space_goes_straight_to_the_plan(self, logged, user):
        space = mk_space(user)
        mk_space(user, kind="garden", name="Frente")
        assert logged.get(self.URL)["Location"] == f"/espacios/{space.pk}/?plantar=tomate"
        assert not Placement.objects.exists()  # the plan adds it, not a link

    def test_many_spaces_ask_which_one(self, logged, user, django_user_model):
        other = django_user_model.objects.create_user(email="otra@example.com")
        a, b = mk_space(user), mk_space(user, name="Cantero")
        foreign = mk_space(other, name="Ajena")
        mk_space(user, kind="garden", name="Frente")
        html = logged.get(self.URL).content.decode()
        for space in (a, b):
            assert f'href="/espacios/{space.pk}/?plantar=tomate"' in html
        assert f"/espacios/{foreign.pk}/" not in html
        assert "Frente" not in html

    def test_no_space_yet_offers_to_make_one(self, logged):
        html = logged.get(self.URL).content.decode()
        assert "Todavía no tenés" in html and 'href="/cosecha/"' in html
        assert 'href="/jardin/"' in logged.get("/catalogo/lavanda/agregar/").content.decode()


class TestFindAndOrder:
    def test_trees(self, client):
        got = set(slugs(client, kind="tree"))
        assert got == set(Plant.objects.filter(lifecycle="tree").values_list("slug", flat=True))

    def test_natives(self, client):
        got = set(slugs(client, nativas="1"))
        assert got == set(Plant.objects.filter(native=True).values_list("slug", flat=True))

    def test_sow_now(self, client, monkeypatch):
        monkeypatch.setattr("apps.catalog.views._this_month", lambda: 12)
        got = set(slugs(client, ahora="1"))
        assert got == {p.slug for p in Plant.objects.all() if 12 in p.sowing_months}

    def test_order(self, client):
        spread = dict(Plant.objects.values_list("slug", "spread_x_cm_max"))
        sizes = [spread[s] for s in slugs(client, orden="chicas")]
        assert sizes == sorted(sizes) and len(sizes) == len(spread)
        best = slugs(client, orden="mendoza")
        assert Plant.objects.get(slug=best[0]).native
        assert best.index("lavanda") < best.index("azalea")  # wants acid soil
        assert slugs(client, orden="x") == slugs(client)


class TestShell:
    @pytest.mark.parametrize(
        "path", ["/catalogo/", "/catalogo/tomate/", "/glosario/", "/glosario/ph/"]
    )
    def test_the_tabs_stay_only_for_people_signed_in(self, client, user, path):
        assert '<nav class="nav' not in client.get(path).content.decode()
        client.force_login(user)
        assert '<nav class="nav' in client.get(path).content.decode()

    def test_facts_count_my_species_once(self, logged, user):
        space, tomato = mk_space(user), Plant.objects.get(slug="tomate")
        for x in (50, 150):
            Placement.objects.create(
                space=space, plant=tomato, x_cm=x, y_cm=50,
                spread_x_cm=60, spread_y_cm=60, height_cm=100,
            )  # fmt: skip
        assert "<b>1</b> en tus espacios" in logged.get("/catalogo/").content.decode()


class TestSheet:
    def test_short_answers_read_without_opening(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        for summary in re.findall(r"<summary><h3>¿Q.*?</summary>", html, re.S):
            assert 'class="faq-short"' in summary

    def test_soil_answer_matches_the_plant(self, client):
        def answer(slug):
            html = client.get(f"/catalogo/{slug}/").content.decode()
            return re.search(r"tierra de mi casa\?</h3><span class=\"faq-short\">([^<]+)", html)[1]

        assert answer("azalea").startswith("Casi seguro que no")
        assert answer("lavanda").startswith("En general sí")

    def test_add_link_for_everybody(self, client):
        assert (
            'href="/catalogo/tomate/agregar/"' in client.get("/catalogo/tomate/").content.decode()
        )
