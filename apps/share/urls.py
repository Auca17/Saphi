"""Share URLs: the public read-only page and the owner's link management."""

from django.urls import path

from . import views

urlpatterns = [
    path("p/<str:token>/", views.public_space, name="share-public"),
]
