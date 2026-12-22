"""Layout regressions caught by reviewing real screenshots."""

import re
from pathlib import Path

from django.conf import settings

STATIC = Path(settings.BASE_DIR) / "static" / "css"


def _rules(css_file):
    return (STATIC / css_file).read_text(encoding="utf-8")


def test_space_cards_are_styled_on_the_list_pages():
    # Jardín/Cosecha do not load sandbox.css; their links rendered as default
    # blue underlined text when the rules lived there.
    for selector in (r"\.plot", r"\.bed-open", r"\.crop"):
        assert re.search(rf"^{selector}\s*\{{", _rules("sections.css"), re.M), selector


def test_todo_title_text_is_one_flex_item():
    # h3.wx is display:flex; a glossary <a> inside bare text became its own
    # flex item and floated away from the sentence ("del ... granizo").
    for name in ("weather/_todo_row.html", "spaces/_task_row.html"):
        tpl = (Path(settings.BASE_DIR) / "templates" / name).read_text(encoding="utf-8")
        for line in tpl.splitlines():
            if 'class="wx"' in line and "{% gloss" in line:
                assert "<span>{% gloss" in line, (name, line.strip())


def test_no_multiline_django_comments_in_templates():
    # Django's {# #} comment is single-line only: a multi-line one renders as
    # visible text (it leaked into the bottom nav and the login page).
    root = Path(settings.BASE_DIR) / "templates"
    offenders = []
    for tpl in root.rglob("*.html"):
        for n, line in enumerate(tpl.read_text(encoding="utf-8").splitlines(), 1):
            if "{#" in line and "#}" not in line[line.index("{#") :]:
                offenders.append(f"{tpl.relative_to(root)}:{n}")
    assert offenders == [], offenders
