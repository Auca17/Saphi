"""Root URL configuration for Saphi."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.waitlist.urls")),
    path("", include("apps.art.urls")),
    path("", include("apps.catalog.urls")),
    path("", include("apps.weather.urls")),
    path("", include("apps.spaces.urls")),
    path("", include("apps.share.urls")),
    path("", include("apps.gamification.urls")),
    path("", include("apps.onboarding.urls")),
]
