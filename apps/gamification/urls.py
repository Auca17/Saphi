"""Gamification URLs: profile tab and the achievements page."""

from django.urls import path

from . import views

urlpatterns = [
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/logros/", views.logros, name="perfil-logros"),
    path("perfil/datos.json", views.datos, name="perfil-datos"),
    path("perfil/borrar/", views.borrar, name="perfil-borrar"),
    path("cuenta-borrada/", views.adios, name="adios"),
]
