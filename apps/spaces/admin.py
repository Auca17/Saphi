"""Admin for spaces and placements."""

from django.contrib import admin

from .models import GroundZone, Placement, ShadeObject, Space


class PlacementInline(admin.TabularInline):
    model = Placement
    extra = 0
    fields = ("plant", "x_cm", "y_cm", "pot_diameter_cm", "count", "planted_at")
    autocomplete_fields = ("plant",)


class ShadeInline(admin.TabularInline):
    model = ShadeObject
    extra = 0
    fields = ("kind", "x_cm", "y_cm", "width_cm", "length_cm", "from_hour", "to_hour", "blocks_pct")


class ZoneInline(admin.TabularInline):
    model = GroundZone
    extra = 0
    fields = ("kind", "x_cm", "y_cm", "width_cm", "length_cm", "round")


@admin.register(Space)
class SpaceAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "user", "width_cm", "length_cm", "created_at")
    list_filter = ("kind",)
    search_fields = ("name", "user__email")
    inlines = (PlacementInline, ShadeInline, ZoneInline)


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ("plant", "space", "x_cm", "y_cm", "pot_diameter_cm", "planted_at")
    list_select_related = ("plant", "space")
    autocomplete_fields = ("plant",)
