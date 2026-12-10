"""Art URLs: the staff gallery for reviewing the procedural drawings."""

from django.urls import path

from . import views

urlpatterns = [
    path("arte/", views.gallery, name="art-gallery"),
]
