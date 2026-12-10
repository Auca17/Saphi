"""Admin for spaces and placements."""

from django.contrib import admin

from .models import Placement, Space


class PlacementInline(admin.TabularInline):
    model = Placement
    extra = 0
    fields = ("plant", "x_cm", "y_cm", "pot_diameter_cm", "count", "planted_at")
    autocomplete_fields = ("plant",)


@admin.register(Space)
class SpaceAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "user", "width_cm", "length_cm", "created_at")
    list_filter = ("kind",)
    search_fields = ("name", "user__email")
    inlines = (PlacementInline,)


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ("plant", "space", "x_cm", "y_cm", "pot_diameter_cm", "planted_at")
    list_select_related = ("plant", "space")
    autocomplete_fields = ("plant",)
