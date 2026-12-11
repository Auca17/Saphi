"""Share URLs: the public read-only page and the owner's link management."""

from django.urls import path

from . import views

urlpatterns = [
    path("p/<str:token>/", views.public_space, name="share-public"),
    path("p/<str:token>/postal.svg", views.postal_svg_view, name="share-postal-svg"),
    path("p/<str:token>/postal.png", views.postal_png_view, name="share-postal-png"),
]
