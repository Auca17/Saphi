"""Catalog admin: plants with inline pair relations, glossary terms."""

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import GlossaryTerm, PairRelation, Plant


class PairRelationInline(admin.TabularInline):
    model = PairRelation
    fk_name = "plant_a"
    extra = 1
    autocomplete_fields = ("plant_b",)
    fields = ("plant_b", "kind", "confidence", "reason", "source")


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "scientific_name",
        "family",
        "kind",
        "sun",
        "water",
        "native",
        "invasive",
        "invasive_ar",
    )
    list_filter = ("kind", "sun", "lifecycle", "native", "invasive", "invasive_ar", "pollinator")
    search_fields = ("name", "name_en", "scientific_name", "family")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ()
    inlines = (PairRelationInline,)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    ("name", "name_en"),
                    ("slug", "scientific_name", "family"),
                    ("kind", "g", "lifecycle"),
                )
            },
        ),
        (
            _("Tamaño adulto (cm)"),
            {
                "fields": (
                    ("height_cm_min", "height_cm_max"),
                    ("spread_x_cm_min", "spread_x_cm_max"),
                    ("spread_y_cm_min", "spread_y_cm_max"),
                    "spacing_cm",
                )
            },
        ),
        (
            _("Raíces (cm)"),
            {
                "fields": (
                    "root_type",
                    ("root_depth_cm_min", "root_depth_cm_max"),
                    ("root_spread_cm_min", "root_spread_cm_max"),
                )
            },
        ),
        (
            _("Cultivo"),
            {
                "fields": (
                    ("sun", "water"),
                    ("sun_hours_min", "sun_hours_ideal", "afternoon_shade_helps"),
                    ("ph_min", "ph_max"),
                    "sowing_months",
                    ("days_to_harvest_min", "days_to_harvest_max"),
                    "default_count",
                )
            },
        ),
        (
            _("Ficha"),
            {
                "fields": (
                    ("rarity", "color", "emoji"),
                    "traits",
                    ("invasive", "invasive_ar", "allelopathic", "pollinator", "native"),
                    ("allelopathy_radius_cm", "allelopathy_sensitive", "keep_from_walls_cm"),
                    ("toxic_people", "toxic_pets", "toxicity_note"),
                    ("local_fit", "local_tips"),
                    "sources",
                )
            },
        ),
    )


@admin.register(PairRelation)
class PairRelationAdmin(admin.ModelAdmin):
    list_display = ("plant_a", "plant_b", "kind", "confidence")
    list_filter = ("kind", "confidence")
    search_fields = ("plant_a__name", "plant_b__name", "reason")
    autocomplete_fields = ("plant_a", "plant_b")


@admin.register(GlossaryTerm)
class GlossaryTermAdmin(admin.ModelAdmin):
    list_display = ("term", "category")
    list_filter = ("category",)
    search_fields = ("term", "short_definition", "explanation", "aliases")
    prepopulated_fields = {"slug": ("term",)}
    filter_horizontal = ("related_terms", "related_plants")
