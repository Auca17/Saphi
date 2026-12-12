"""S3/O3: glossary terms auto-link where beginners read jargon.

GlossLinker links the first occurrence of each term per instance; this
suite covers the wiring that reuses it: `text_html` on sandbox issue
dicts, `facts_html` on the plant sheet payload, and `{% gloss %}` on the
Inicio precaution rows.
"""

import re

import pytest
from django.utils import timezone

from apps.catalog.glosslink import GlossLinker
from apps.catalog.models import Plant
from apps.spaces.engine import compute_issues
from apps.spaces.example import seed_example
from apps.spaces.models import Placement, Space
from apps.spaces.serializers import sheet_payload
from apps.weather.models import Forecast

pytestmark = pytest.mark.django_db

TODAY = timezone.localdate()
GLOSS_RE = re.compile(r'<a class="gloss" href="/glosario/([a-z0-9-]+)/">')


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("vecina@example.com")


def _no_nested_anchors(html: str) -> bool:
    """True when no <a ...> opens inside another anchor."""
    return re.search(r"<a [^>]*>(?:(?!</a>).)*<a ", html) is None


class TestIssueTextHtml:
    def test_issue_dicts_carry_text_html_and_plain_text(self, user):
        space = seed_example(user, "garden")
        issues = compute_issues(space)
        assert issues, "the seeded example should produce issues"
        for i in issues:
            assert "text_html" in i, i
            assert "<a" not in i["text"]  # the plain copy stays unlinked
            assert i["text_html"] != ""  # safe HTML, escaped or linked

    def test_term_links_exactly_once_across_a_spaces_issues(self, user):
        # "maceta" appears in the alkaline-soil advice and again in the
        # invasive-plant advice of the same space; one GlossLinker per
        # compute_issues call links it only the first time.
        space = seed_example(user, "garden")
        issues = compute_issues(space)
        mentions = sum(1 for i in issues if "maceta" in i["text"].lower())
        assert mentions >= 2, "fixture must exercise cross-issue dedup"
        links = sum(i["text_html"].count("/glosario/maceta-y-drenaje/") for i in issues)
        assert links == 1

    def test_issue_links_look_like_gloss_links(self, user):
        space = seed_example(user, "garden")
        html = " ".join(i["text_html"] for i in compute_issues(space))
        assert GLOSS_RE.search(html), "expected at least one gloss link"
        assert _no_nested_anchors(html)


class TestGlossLinkerNeverNests:
    def test_overlapping_terms_link_the_longest_once(self):
        # "Helada tardía" contains the shorter term "Helada": the longest
        # label wins and no anchor opens inside another anchor.
        linker = GlossLinker()
        out = str(linker.link("Ojo con la helada tardía de octubre."))
        assert 'href="/glosario/helada-tardia/"' in out
        assert out.count("<a ") == 1
        assert _no_nested_anchors(out)

    def test_escapes_input_and_keeps_safe_anchors(self):
        linker = GlossLinker()
        out = str(linker.link('<b>Helada</b> & "aviso"'))
        assert "<b>" not in out and "&lt;b&gt;" in out
        assert 'href="/glosario/helada/"' in out


class TestSheetFactsHtml:
    def test_facts_html_links_sun_ph_and_lifecycle(self, user):
        space = Space.objects.create(
            user=user, name="Cantero", kind="harvest", width_cm=200, length_cm=200
        )
        # Lechuga: Media sombra / Anual — both seeded glossary terms.
        pl = Placement.objects.create(
            space=space, plant=Plant.objects.get(slug="lechuga"), x_cm=50, y_cm=50
        )
        facts = sheet_payload(pl)["plant"]["facts_html"]
        assert facts["sun"] == '<a class="gloss" href="/glosario/media-sombra/">Media sombra</a>'
        assert facts["ph"] == '<a class="gloss" href="/glosario/ph/">pH</a>'
        assert facts["life"] == '<a class="gloss" href="/glosario/anual/">Anual</a>'
        assert _no_nested_anchors("".join(facts.values()))

    def test_catalog_rows_do_not_carry_facts_html(self, user):
        # plant_dict is also embedded in the sandbox catalog; the HTML
        # extras belong to the sheet payload only.
        space = seed_example(user, "garden")
        from apps.spaces.serializers import space_state

        state = space_state(space)
        assert all("facts_html" not in c for c in state["catalog"])


class TestInicioPrecautionGloss:
    def test_precaution_links_glossary_term(self, client, user):
        user.zone = "capital"
        user.save(update_fields=["zone"])
        client.force_login(user)
        # A space with a crop both lets the hail precaution apply (the
        # user grows something hail can ruin) and keeps the onboarding
        # middleware from redirecting /inicio/ to /guia/.
        space = Space.objects.create(
            user=user, name="Huerta", kind="harvest", width_cm=200, length_cm=200
        )
        Placement.objects.create(
            space=space, plant=Plant.objects.get(slug="tomate"), x_cm=50, y_cm=50
        )
        # WMO code 96 = thunderstorm with hail → the "Cubrí la huerta del
        # granizo" precaution; "granizo" is a glossary term. The forecast
        # must be TODAY: since the distill pass 'Hoy' only lists today's
        # precautions, a tomorrow forecast only shows in the week line.
        Forecast.objects.create(
            zone="capital",
            date=TODAY,
            temperature_max_c=26.0,
            temperature_min_c=14.0,
            precipitation_mm=12.0,
            precipitation_probability=70,
            wind_gusts_kmh=15.0,
            humidity_min_pct=60.0,
            weather_code=96,
        )
        html = client.get("/inicio/").content.decode()
        assert 'class="gloss"' in html
        assert "/glosario/granizo/" in html
        # Never inside attributes: aria-labels stay plain text.
        assert not re.search(r'aria-label="[^"]*<a ', html)
        assert _no_nested_anchors(html)
