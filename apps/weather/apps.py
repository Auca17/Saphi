"""M4: weather forecasts, alerts and precautions for Mendoza."""

from django.apps import AppConfig


class WeatherConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.weather"
