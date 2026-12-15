"""Weather models (M4): one cached 5-day forecast row per zone and day.

Rows are upserted daily by the `fetch_forecast` cron command. When a fetch
fails the old rows stay — the UI always shows the last good data.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.waitlist.models import Zone


class Forecast(models.Model):
    """One forecast day for a zone, as returned by Open-Meteo."""

    zone = models.CharField(max_length=32, choices=Zone.choices)
    date = models.DateField()
    temperature_max_c = models.FloatField(_("máxima °C"))
    temperature_min_c = models.FloatField(_("mínima °C"))
    precipitation_mm = models.FloatField(_("lluvia mm"))
    precipitation_probability = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text=_("Probabilidad máxima de lluvia (0–100).")
    )
    wind_gusts_kmh = models.FloatField(_("ráfagas km/h"))
    humidity_min_pct = models.FloatField(_("humedad mínima %"))
    humidity_max_pct = models.FloatField(_("humedad máxima %"), null=True, blank=True)
    dew_point_min_c = models.FloatField(
        _("punto de rocío mínimo °C"),
        null=True,
        blank=True,
        help_text=_("Mínimo horario del día. Vacío en pronósticos viejos."),
    )
    et0_mm = models.FloatField(
        _("agua que pierde la tierra, mm"),
        null=True,
        blank=True,
        help_text=_("ET0 diario de Open-Meteo (mm). Vacío en pronósticos viejos."),
    )
    weather_code = models.PositiveSmallIntegerField(
        help_text=_("Código WMO de Open-Meteo (96/99 = tormenta con granizo).")
    )
    fetched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date"]
        constraints = [
            models.UniqueConstraint(fields=["zone", "date"], name="unique_forecast_zone_date"),
        ]

    def __str__(self):
        return f"{self.get_zone_display()} {self.date}"


class PrecautionDone(models.Model):
    """A precaution checkbox the user ticked on Inicio.

    `key` carries the target date ("<kind>-<YYYY-MM-DD>"), so a forecast
    refresh never resurrects a done item and counts stay server-side for
    the future 'Weather-ready' achievement (GM-5).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="precautions_done"
    )
    key = models.CharField(max_length=64)
    done_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="unique_precaution_done"),
        ]

    def __str__(self):
        return f"{self.user} · {self.key}"
