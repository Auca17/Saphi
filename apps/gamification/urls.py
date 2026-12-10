"""Gamification URLs: profile tab and the achievements page."""

from django.urls import path

from . import views

urlpatterns = [
    path("perfil/logros/", views.logros, name="perfil-logros"),
]
