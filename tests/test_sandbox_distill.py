"""Distill pass pins (D-PR): the sandbox sheds chrome for a beginner.

Source-level rules mirrored from the founder's distill spec:
- the rail keeps four tools: +, a LABELED "Ver raíces", Problemas, Deshacer
- shadows + the map key live as labeled rows inside the Detalles sheet
- the sun panel lost the arc/slider/season toggle; one sentence + a switch
- Detalles lost the grid / pH / water-average engineering rows
- the roots view lost rotated layer labels + the depth-multiplier readout
- the plant sheet reads in beginner order with plain "Riego" wording
- flagged plants pulse ONCE (no infinite breathe); reduced-motion covered
- the share sheet has one primary action; extras behind "Más opciones"
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "static/js/sandbox.js").read_text(encoding="utf-8")
CSS = (ROOT / "static/css/sandbox.css").read_text(encoding="utf-8")
TPL = (ROOT / "templates/spaces/sandbox.html").read_text(encoding="utf-8")
SHARE = (ROOT / "static/js/share.js").read_text(encoding="utf-8")
SHARE_CSS = (ROOT / "static/css/share.css").read_text(encoding="utf-8")


class TestToolRail:
    def test_rail_keeps_four_tools(self):
        rail = re.search(r'class="tools[^"]*"[\s\S]*?</div>', TPL).group(0)
        assert sorted(re.findall(r'data-act="([a-z-]+)"', rail)) == [
            "add",
            "issues",
            "roots",
            "undo",
        ]

    def test_roots_is_a_labeled_button(self):
        """Founder's flagship: visible text, not an icon-only guess."""
        m = re.search(r'data-act="roots"[^>]*>([\s\S]*?)</button>', TPL)
        assert m and "Ver raíces" in m.group(1)

    def test_retired_tools_are_gone(self):
        for act in ("sun", "toggle-issues", "legend"):
            assert f'data-act="{act}"' not in TPL
        assert "legend-pop" not in TPL, "the map-key popover folded into Detalles"


class TestDetailsSheet:
    def test_sun_and_legend_rows_live_in_details(self):
        m = re.search(r"function openDetails\(\) \{([\s\S]*?)\n\}", JS)
        body = m.group(1)
        assert "Ver sombras" in body
        assert "Referencias" in body
        assert 'data-act="shadows"' in body

    def test_engineering_rows_are_gone(self):
        for txt in ("Cuadrícula", "Agua promedio", "pH probable"):
            assert txt not in JS


class TestSunPanel:
    def test_arc_slider_and_season_are_gone(self):
        for dead in (
            'id="sun-hour"',
            "sun-arc",
            "arc-sun",
            'data-act="season"',
            "openSun",
            "sunUi",
            "startShadeSweep",
        ):
            assert dead not in JS

    def test_one_plain_sentence_remains(self):
        """The engine explains the shade in words, not in degrees."""
        assert "sunSentence" in JS
        assert "sobre el horizonte" not in JS


class TestRootsView:
    def test_rotated_layer_labels_are_gone(self):
        assert "layer-name" not in JS
        assert "layer-name" not in CSS
        # one small legend line keeps the layer meaning
        assert "tierra vegetal" in JS and "caliche" in JS

    def test_depth_multiplier_readout_is_gone(self):
        assert "exagger" not in JS
        assert "Profundidad en cm" not in JS

    def test_root_rows_drop_jargon(self):
        """The picker rows show name + depth + spread, not root_type."""
        m = re.search(r'class="rt-row"[\s\S]{0,600}?</button>', JS)
        assert m and "root_type" not in m.group(0)


class TestFirstLook:
    def test_problems_tile_says_para_revisar(self):
        assert "Para revisar" in JS
        assert "> Problemas" not in JS

    def test_one_badge_per_plant_worst_wins(self):
        m = re.search(r"function flagMap\(list\) \{([\s\S]*?)\n\}", JS)
        body = m.group(1)
        assert '"crit"' in body, "worst severity must win the single badge"

    def test_mild_flags_use_a_calm_badge(self):
        """warn flags render var(--warn) — red is reserved for crit."""
        assert re.search(r'class="breathe"[^}]*stroke="var\(--\$\{flag\}\)', JS)
        assert re.search(r'fill="var\(--\$\{flag\}\)"', JS)


class TestBreathePulse:
    def test_breathe_runs_once(self):
        m = re.search(r"\.pl \.breathe\s*\{[^}]*animation:\s*breathe\s+([^;}]+)", CSS)
        assert m, "no .breathe rule"
        spec = m.group(1)
        assert "infinite" not in spec, "the pulse must not loop"
        assert "forwards" in spec

    def test_pulse_only_for_new_flags(self):
        """The ring plays when a flag appears, not on every redraw."""
        m = re.search(r"!seenBadges\.has\([^)]*\)[^;]*breatheN", JS)
        assert m, "breathe emission must be gated on the flag being new"


class TestReducedMotion:
    def test_sandbox_css_has_a_reduced_motion_block(self):
        assert "@media (prefers-reduced-motion: reduce)" in CSS


class TestPlantSheet:
    def test_facts_read_in_beginner_order(self):
        m = re.search(r"const keyFactsHTML[\s\S]*?\n\};", JS)
        body = m.group(0)
        order = [
            body.index("Dónde"),
            body.index("Riego"),
            body.index("Cuánto lugar"),
            body.index("Cuándo sembrar"),
            body.index("Cuándo cosechar"),
            body.index("Con quién"),
        ]
        assert order == sorted(order), "facts must read in the beginner order"

    def test_riego_uses_plain_words(self):
        assert "seguido" in JS and "Riego" in JS
        assert "/10" not in re.search(r"const keyFactsHTML[\s\S]*?\n\};", JS).group(0)

    def test_sizes_in_metres_when_big(self):
        body = re.search(r"const fmtSize[\s\S]*?\n\};", JS).group(0)
        assert "100" in body

    def test_jargon_is_gone(self):
        assert 'class="sci"' not in JS, "no scientific/family name under the title"
        facts = re.search(r"const keyFactsHTML[\s\S]*?\n\};", JS).group(0)
        assert "pH" not in facts, "no pH row for beginners"


class TestLabelVsAxis:
    def test_labels_stay_clear_of_the_rulers(self):
        """Exterior labels clamp inside the bed: no text over the 1 m tick
        or the left-hand metre column."""
        assert re.search(r"clamp\(p\.x, lw / 2 \+ 2 \* px, W - lw / 2 - 2 \* px\)", JS)
        assert re.search(r"Math\.max\(rowY\(p, row\)", JS)


class TestShareSheet:
    def test_one_primary_plus_more_options(self):
        m = re.search(r"function sheetHtml\([\s\S]*?`;", SHARE)
        body = m.group(0)
        assert 'data-sact="more"' in body
        assert "Más opciones" in body
        # name toggle + revoke sit behind the disclosure
        more = body.index('data-sact="more"')
        assert body.index('data-sact="name"') > more
        assert body.index('data-sact="revoke"') > more

    def test_whatsapp_and_copy_are_the_fallback(self):
        """Without navigator.share the fallback shows WhatsApp + Copiar."""
        m = re.search(r"navigator\.share\s*\?[\s\S]*?:([\s\S]*?)\n\s*}", SHARE)
        assert m, "native share should be conditional"
        fallback = m.group(1)
        assert "WhatsApp" in fallback and 'data-sact="copy"' in fallback

    def test_more_options_disc_styles(self):
        assert ".share-more" in SHARE_CSS
        assert 'data-sact="more"' in SHARE


class TestPlantPanel:
    """The plant sheet opens with how it is; the rest waits closed."""

    sheet = re.search(r"async function openPlant[\s\S]*?\n\}", JS).group(0)

    def test_status_then_needs_then_closed_topics(self):
        order = ["stagesHTML(uid", 'id="plant-issues"', "Lo que necesita", 'topic("sun"']
        found = [self.sheet.index(part) for part in [*order, 'topic("size"']]
        assert found == sorted(found)

    def test_sun_topic_hides_without_drawn_shades(self):
        """No shades, no hours: the line would open onto nothing."""
        assert "!sunHours[uid])" in self.sheet
        assert "sunTopic.hidden = !sunHours[selected]" in JS

    def test_topic_ids_do_not_clash_with_the_details_sheet(self):
        assert 'id="topic-${id}-body"' in JS
        assert JS.count('id="sun-body"') == 1
