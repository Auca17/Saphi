"""Accounts URLs: the two-step email-code login."""

from django.urls import path

from . import views

urlpatterns = [
    path("entrar/", views.entrar, name="login"),
    path("entrar/codigo/", views.codigo, name="login-code"),
    path("salir/", views.salir, name="logout"),
    path("salida/", views.salida, name="salida"),
]
