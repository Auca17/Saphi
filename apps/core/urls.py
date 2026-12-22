"""Core URLs: health check and the privacy page."""

from django.urls import path

from . import cron, views

urlpatterns = [
    path("healthz", views.healthz, name="healthz"),
    path("robots.txt", views.robots_txt, name="robots"),
    path("api/cron/diario/", cron.daily, name="cron_daily"),
    path("privacidad/", views.privacy, name="privacy"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("offline/", views.offline, name="offline"),
    path("inicio/", views.inicio, name="inicio"),
    path("jardin/", views.jardin, name="jardin"),
    path("cosecha/", views.cosecha, name="cosecha"),
]
