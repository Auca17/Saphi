"""Onboarding admin: append-only funnel events + a staff stats page (O4)."""

import statistics

from django.contrib import admin
from django.db.models import Count
from django.template.response import TemplateResponse
from django.urls import path
from django.utils.translation import gettext_lazy as _

from .models import FunnelEvent

FUNNEL_ORDER = (
    FunnelEvent.Step.ONBOARDING_STARTED,
    FunnelEvent.Step.STEP_1_DONE,
    FunnelEvent.Step.STEP_2_DONE,
    FunnelEvent.Step.STEP_3_DONE,
    FunnelEvent.Step.COMPLETED,
    FunnelEvent.Step.SKIPPED,
    FunnelEvent.Step.FIRST_SPACE_CREATED,
)


@admin.register(FunnelEvent)
class FunnelEventAdmin(admin.ModelAdmin):
    list_display = ("user", "step", "created_at")
    list_filter = ("step",)
    date_hierarchy = "created_at"
    # Events are append-only facts: nothing here is editable.
    readonly_fields = ("user", "step", "created_at")
    change_list_template = "admin/onboarding/funnelevent_change_list.html"

    def get_urls(self):
        stats = path(
            "stats/",
            self.admin_site.admin_view(self.stats_view),
            name="onboarding_funnel_stats",
        )
        return [stats] + super().get_urls()

    def stats_view(self, request):
        """Counts per step, conversion to completed/first space, median time."""
        counts = dict(
            FunnelEvent.objects.values("step").annotate(n=Count("id")).values_list("step", "n")
        )
        rows = [{"label": step.label, "count": counts.get(step, 0)} for step in FUNNEL_ORDER]

        started = counts.get(FunnelEvent.Step.ONBOARDING_STARTED, 0)

        def pct(step):
            return f"{counts.get(step, 0) / started:.0%}" if started else "—"

        metrics = [
            {
                "label": _("Conversión a primer espacio"),
                "value": pct(FunnelEvent.Step.FIRST_SPACE_CREATED),
            },
            {
                "label": _("Conversión a guía completada"),
                "value": pct(FunnelEvent.Step.COMPLETED),
            },
            {
                "label": _("Mediana hasta el primer espacio"),
                "value": self._median_time_to_first_space(),
            },
        ]
        return TemplateResponse(
            request,
            "admin/onboarding/funnel_stats.html",
            {
                **self.admin_site.each_context(request),
                "title": _("Estadísticas del onboarding"),
                "rows": rows,
                "metrics": metrics,
            },
        )

    @staticmethod
    def _median_time_to_first_space():
        """Median seconds between onboarding_started and first_space_created.

        Computed per user — only users with both events count — so a starter
        who never finished does not skew the number.
        """
        started_at = {
            e.user_id: e.created_at
            for e in FunnelEvent.objects.filter(step=FunnelEvent.Step.ONBOARDING_STARTED)
        }
        deltas = [
            (e.created_at - started_at[e.user_id]).total_seconds()
            for e in FunnelEvent.objects.filter(step=FunnelEvent.Step.FIRST_SPACE_CREATED)
            if e.user_id in started_at
        ]
        if not deltas:
            return "—"
        seconds = int(statistics.median(deltas))
        return f"{seconds // 60}:{seconds % 60:02d}"
