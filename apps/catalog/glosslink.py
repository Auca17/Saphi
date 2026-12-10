"""Auto-link glossary terms inside short UI texts.

One GlossLinker is used per page render (see the `gloss` template tag): the
first occurrence of each term — matching the term itself or one of its
aliases — becomes a link to /glosario/<slug>/; later occurrences on the
same page stay plain text. The input text is always escaped; only the
anchor tags are added.
"""

import html
import re

from django.utils.safestring import mark_safe

from .models import GlossaryTerm

WORD = r"(?<!\w)({terms})(?!\w)"


class GlossLinker:
    """Links glossary terms, remembering which slugs were already linked."""

    def __init__(self):
        # slug -> regex for its first not-yet-linked occurrence. Longest
        # labels first so "raíz pivotante" wins over "raíz".
        labels = {}
        for term in GlossaryTerm.objects.values("term", "slug", "aliases"):
            for label in [term["term"], *term["aliases"]]:
                labels[label] = term["slug"]
        entries = sorted(labels.items(), key=lambda e: -len(e[0]))
        self._slug_by_label = {e[0].lower(): e[1] for e in entries}
        self._pattern = (
            re.compile(
                r"(?<!\w)(" + "|".join(re.escape(label) for label, _ in entries) + r")(?!\w)",
                re.IGNORECASE,
            )
            if entries
            else None
        )
        self._linked = set()

    def link(self, text):
        """Return safe HTML with the first occurrence of each term linked."""
        text = str(text)
        if not self._pattern or not text:
            # The input is escaped; mark_safe only keeps the escaping intact.
            return mark_safe(html.escape(text))  # noqa: S308

        out, cursor = [], 0
        for match in self._pattern.finditer(text):
            slug = self._slug_by_label.get(match.group(0).lower())
            if slug is None or slug in self._linked:
                continue
            out.append(html.escape(text[cursor : match.start()]))
            anchor = f'<a class="gloss" href="/glosario/{slug}/">{html.escape(match.group(0))}</a>'
            out.append(anchor)
            cursor = match.end()
            self._linked.add(slug)
        out.append(html.escape(text[cursor:]))
        return mark_safe("".join(out))  # noqa: S308 — every fragment is escaped
