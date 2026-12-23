"""Catalog URLs: public plant catalog and beginner glossary."""

from django.urls import path

from . import views

urlpatterns = [
    path("catalogo/", views.catalog_index, name="catalog-index"),
    path("catalogo/<slug:slug>/", views.plant_detail, name="plant-detail"),
    path("catalogo/<slug:slug>/guardar/", views.plant_save, name="plant-save"),
    path("glosario/", views.glossary_index, name="glossary-index"),
    path("glosario/<slug:slug>/", views.glossary_detail, name="glossary-detail"),
]
