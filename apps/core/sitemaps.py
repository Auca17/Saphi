"""sitemap.xml: the public pages search engines should index.

Only anonymous, shareable content goes here — the landing, the catalog,
the glossary and the privacy page. Signed-in screens, shared spaces and
the API stay out (robots.txt also disallows them).
"""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.catalog.models import GlossaryTerm, Plant


class StaticPagesSitemap(Sitemap):
    changefreq = "weekly"

    def items(self):
        return ["landing", "catalog-index", "glossary-index", "privacy"]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "landing" else 0.6


class PlantSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return Plant.objects.order_by("pk").only("slug")

    def location(self, plant):
        return reverse("plant-detail", args=[plant.slug])


class GlossarySitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.5

    def items(self):
        return GlossaryTerm.objects.order_by("pk").only("slug")

    def location(self, term):
        return reverse("glossary-detail", args=[term.slug])


SITEMAPS = {
    "pages": StaticPagesSitemap,
    "plants": PlantSitemap,
    "glossary": GlossarySitemap,
}
