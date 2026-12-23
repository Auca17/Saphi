"""Spaces: sandbox page + the JSON API consumed by static/js/sandbox.js."""

from django.urls import path

from . import api, views

urlpatterns = [
    path("catalogo/<slug:slug>/agregar/", views.plant_add, name="plant-add"),
    path("cosecha/anotar/", views.harvest_note, name="harvest-note"),
    path("cosecha/fechas/", views.planted_dates, name="planted-dates"),
    path("espacios/nuevo/", views.space_create, name="space-create"),
    path("espacios/ejemplo/<str:kind>/", views.space_example, name="space-example"),
    path("espacios/<int:pk>/", views.sandbox, name="sandbox"),
    path(
        "espacios/<int:pk>/plantas/<int:pid>/sembrada/",
        views.placement_planted,
        name="placement-planted",
    ),
    path("espacios/tareas/<str:key>/hecha/", views.task_done, name="task-done"),
    path("espacios/tareas/<str:key>/posponer/", views.task_snooze, name="task-snooze"),
    path("api/marcadores/<str:kind>/", api.markers_view, name="api-markers"),
    path("api/espacios/<int:pk>/", api.space_state_view, name="api-space"),
    path("api/espacios/<int:pk>/raices/", api.roots_view, name="api-space-roots"),
    path("api/espacios/<int:pk>/plantas/", api.placement_create_view, name="api-placement-create"),
    path(
        "api/espacios/<int:pk>/plantas/<int:pid>/",
        api.placement_view,
        name="api-placement",
    ),
    path(
        "api/espacios/<int:pk>/plantas/<int:pid>/hoja/",
        api.placement_sheet_view,
        name="api-placement-sheet",
    ),
    path(
        "api/espacios/<int:pk>/plantas/<int:pid>/cosechas/",
        api.harvest_create_view,
        name="api-harvest-create",
    ),
    path(
        "api/espacios/<int:pk>/plantas/<int:pid>/cosechas/<int:hid>/",
        api.harvest_delete_view,
        name="api-harvest-delete",
    ),
    path("api/espacios/<int:pk>/sombras/", api.shade_create_view, name="api-shade-create"),
    path("api/espacios/<int:pk>/sombras/<int:sid>/", api.shade_view, name="api-shade"),
    path("api/espacios/<int:pk>/zonas/", api.zone_create_view, name="api-zone-create"),
    path("api/espacios/<int:pk>/zonas/<int:zid>/", api.zone_view, name="api-zone"),
    path("api/espacios/<int:pk>/editar/", api.space_view, name="api-space-edit"),
]
