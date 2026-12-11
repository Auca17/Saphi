"""Onboarding URLs: the three guided steps, skip, and coach-mark dismiss."""

from django.urls import path

from . import views

urlpatterns = [
    path("guia/", views.guide, name="guide"),
    path("guia/espacio/", views.guide_space, name="guide-space"),
    path("guia/plantas/", views.guide_plants, name="guide-plants"),
    path("guia/saltar/", views.guide_skip, name="guide-skip"),
    path("guia/vista/", views.guide_coach_seen, name="guide-coach-seen"),
]
