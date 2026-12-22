"""Public read-only catalog: /catalogo/ with HTMX search and plant sheets."""

import re

import pytest

from apps.catalog.models import Plant
from apps.catalog.templatetags.catalog_extras import msize

pytestmark = pytest.mark.django_db


def plant(sci):
    return Plant.objects.get(scientific_name=sci)


class TestCatalogIndex:
    def test_lists_all_species(self, client):
        response = client.get("/catalogo/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Lavanda" in html
        assert "Zanahoria" in html
        assert "Catálogo" in html

    def test_search_filters_by_common_and_scientific_name(self, client):
        html = client.get("/catalogo/", {"q": "tomate"}).content.decode()
        assert "Tomate" in html
        assert "Lavanda" not in html
        html = client.get("/catalogo/", {"q": "lavandula"}).content.decode()
        assert "Lavanda" in html
        assert "Tomate" not in html

    def test_kind_filter(self, client):
        html = client.get("/catalogo/", {"kind": "harvest"}).content.decode()
        assert "Tomate" in html
        assert "Lavanda" not in html

    def test_htmx_search_returns_only_the_list(self, client):
        response = client.get("/catalogo/", {"q": "ment"}, headers={"HX-Request": "true"})
        html = response.content.decode()
        assert "Menta" in html
        assert "<html" not in html  # partial, not a full page

    def test_empty_result_message(self, client):
        html = client.get("/catalogo/", {"q": "zzzqqq"}).content.decode()
        assert "Ninguna planta coincide" in html


class TestCatalogRows:
    """Distill pass: quieter rows — exception-only pills, metric sizes."""

    def test_subtitle_speaks_plain(self, client):
        html = client.get("/catalogo/").content.decode()
        assert "con el lugar que ocupan de grandes" in html
        assert "Los tamaños son de planta adulta" not in html

    def test_full_sun_is_the_default_not_a_pill(self, client):
        """'Sol pleno' stops repeating on every row; only the shade
        exceptions ('Media sombra'/'Sombra') keep the pill."""
        html = client.get("/catalogo/").content.decode()
        assert "Sol pleno" not in html
        assert "Media sombra" in html  # lechuga, azalea, menta, hortensia

    def test_sizes_read_in_metres_from_a_metre_up(self, client):
        html = client.get("/catalogo/").content.decode()
        assert "<span>8 m de ancho</span><span>12 m de alto</span>" in html
        assert "<span>60 cm de ancho</span><span>60 cm de alto</span>" in html

    def test_each_measure_has_its_own_line(self, client):
        """'90 cm de ancho · 1 m de alto' used to wrap mid-measure or leave
        a dangling dot; on a card each measure is a line."""
        html = client.get("/catalogo/").content.decode()
        line = re.search(r'<p class="cat-size">(.*?)</p>', html).group(1)
        assert line.count("<span>") == 2
        assert "·" not in line


class TestCatalogFilters:
    """Sun, water and toxicity narrow the list; they add up with the rest."""

    @staticmethod
    def slugs(client, **params):
        html = client.get("/catalogo/", params).content.decode()
        return set(re.findall(r'cat-card" href="/catalogo/([^/"]+)/"', html))

    def test_sun_and_shade_split_the_catalog(self, client):
        sun, shade = self.slugs(client, sol="sol"), self.slugs(client, sol="sombra")
        assert "tomate" in sun and "azalea" in shade
        assert not sun & shade
        assert sun | shade == self.slugs(client)

    def test_low_water(self, client):
        names = self.slugs(client, riego="poco")
        assert "lavanda" in names
        assert "hortensia" not in names

    def test_no_toxic_also_drops_plants_with_a_toxic_part(self, client):
        """A tomato is food, but its leaves carry a note: not 'sin tóxicas'."""
        names = self.slugs(client, toxicas="no")
        assert "tomate" not in names
        toxic = Plant.objects.exclude(toxicity_note="") | Plant.objects.filter(toxic_pets=True)
        assert toxic.exists() and names
        assert not names & set(toxic.values_list("slug", flat=True))

    def test_filters_add_up_with_kind_and_search(self, client):
        both = self.slugs(client, kind="garden", riego="poco")
        assert both and both < self.slugs(client, riego="poco")
        assert self.slugs(client, riego="poco", q="lavanda") == {"lavanda"}

    def test_unknown_values_are_ignored(self, client):
        assert self.slugs(client, sol="luna", riego="x", toxicas="x") == self.slugs(client)

    def test_form_keeps_what_was_chosen(self, client):
        html = client.get("/catalogo/", {"sol": "sombra", "kind": "garden"}).content.decode()
        assert re.search(r'value="sombra"[^>]*checked', html)
        assert re.search(r'id="cat-kind"[^>]*value="garden"', html)


class TestMsize:
    """The msize filter: metres (comma decimal) at ≥ 100 cm, else cm."""

    def test_metres_from_one_metre_up(self):
        assert msize(800, 800) == "8 m"
        assert msize(400, 500) == "4–5 m"
        assert msize(120, 120) == "1,2 m"
        assert msize(90, 150) == "0,9–1,5 m"

    def test_centimetres_below_a_metre(self):
        assert msize(60, 60) == "60 cm"
        assert msize(30, 80) == "30–80 cm"


class TestPlantDetail:
    def test_detail_page_by_slug(self, client):
        response = client.get("/catalogo/lavanda/")
        assert response.status_code == 200
        html = response.content.decode()
        assert "Lavanda" in html
        assert "Lavandula angustifolia" in html
        assert "Sol pleno" in html
        assert "<b>Poco</b>" in html  # water 2 -> the beginner word
        assert "Nativa" not in html

    def test_water_score_maps_to_a_word(self, client):
        """'Agua N/10' was engineering output; thresholds: >=7 'seguido',
        4-6 'medio', <=3 'poco' (riego tag, documented in catalog_extras)."""
        html = client.get("/catalogo/tomate/").content.decode()
        assert "<b>Seguido</b>" in html  # water 7
        assert "Agua 7/10" not in html

    def test_jargon_rows_are_gone(self, client):
        """Emoji, family, the doubled pH pill, 'Marco de plantación' and
        the root-type row are removed — the data stays in the model."""
        html = client.get("/catalogo/tomate/").content.decode()
        assert 'class="pemo"' not in html
        assert "🍅" not in html
        assert "Solanaceae" not in html
        assert "Marco de plantación" not in html
        assert "fasciculada" not in html

    def test_ph_lives_only_inside_the_soil_row(self, client):
        html = client.get("/catalogo/lavanda/").content.decode()
        assert "6,5–8" in html
        # demo-v4: the "how do I check my pH" help block is separate guidance
        facts = re.sub(r'<details class="ph-help.*?</details>', "", html, flags=re.S)
        assert facts.count("pH") == 1  # was twice: facts pill + soil row
        assert 'href="/glosario/ph/"' in html

    def test_spacing_merged_into_how_much_room(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        assert "a 60 cm de otras plantas" in html
        html = client.get("/catalogo/acacia-negra/").content.decode()
        assert "8 m de ancho" in html and "12 m de alto" in html
        assert "a 8 m de otras plantas" in html

    def test_sections_follow_the_beginners_questions(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        order = ["Dónde", "Riego", "Cuánto lugar", "Cuándo sembrar", "Con quién se lleva"]
        positions = [html.index(label) for label in order]
        assert positions == sorted(positions)

    def test_basics_and_safety_show_first_and_the_rest_waits_closed(self, client):
        """What it needs and what can hurt lead, every block has its title,
        and the questions wait closed at the end."""
        html = client.get("/catalogo/tomate/").content.decode()
        first, rest = html.split("Cómo crece</h2>")
        assert "<details" not in first
        for label in ("Dónde", "Riego", "Cuánto lugar", "Cuándo sembrar", "Qué parte es tóxica"):
            assert label in first, label
        titles = (
            "¿Qué la suele atacar?",
            "¿Qué hago si la veo atacada?",
            "¿Qué veneno le pongo?",
            "¿Le sirve la tierra de mi casa?",
        )
        faq = rest[rest.index("Preguntas frecuentes") :]
        for title in titles:
            assert f"<summary><h3>{title}</h3>" in faq, title
        for title in ("Dónde va", "Con quién se lleva"):
            assert f"<h2>{title}</h2>" in rest, title
        assert "Cuándo cosechar" in rest
        assert not re.search(r"<details[^>]*\sopen", html)

    def test_evidence_sits_behind_the_confidence_pill(self, client):
        """No footnote paragraphs: the confidence pill taps into the
        glossary entry that explains 'documentado' vs 'tradicional'."""
        html = client.get("/catalogo/tomate/").content.decode()
        assert "Documentado: respaldado" not in html
        assert "Fuentes:" not in html
        assert "/glosario/relacion-entre-plantas/" in html

    def test_shows_pair_relations_with_reason_and_confidence(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        assert "Albahaca" in html
        assert "compañera tradicional" in html
        assert "Tradicional" in html
        assert "Maíz" in html  # the bad pair

    def test_flags_are_labeled(self, client):
        html = client.get("/catalogo/acacia-negra/").content.decode()
        assert "Invasora en Argentina" in html
        html = client.get("/catalogo/ceibo/").content.decode()
        assert "Nativa" in html

    def test_unknown_slug_is_404(self, client):
        assert client.get("/catalogo/nada/").status_code == 404

    def test_sowing_months_shown_for_crops(self, client):
        html = client.get("/catalogo/tomate/").content.decode()
        assert "ago" in html.lower() or "agosto" in html.lower()


class TestGlossaryAutoLink:
    def test_first_occurrence_of_a_term_is_linked(self, client):
        html = client.get("/catalogo/lavanda/").content.decode()
        assert html.count('href="/glosario/perenne/"') == 1
        assert "Perenne</a>" in html

    def test_alias_matches(self, client):
        html = client.get("/catalogo/acacia-negra/").content.decode()
        assert 'href="/glosario/especie-invasora/"' in html

    def test_text_is_escaped(self):
        from apps.catalog.glosslink import GlossLinker

        linker = GlossLinker()
        out = str(linker.link('<img src=x onerror="x"> pH 7'))
        assert "<img" not in out
        assert "&lt;img" in out
        assert 'href="/glosario/ph/"' in out
