"""Weather URLs: zone picker and the tappable day detail."""

from django.urls import path

from . import views

urlpatterns = [
    path("clima/zona/", views.set_zone, name="weather-set-zone"),
    path("clima/dia/<slug:day>/", views.day_detail, name="weather-day"),
    path("clima/precaucion/<str:key>/", views.toggle_precaution, name="weather-prec-toggle"),
]
