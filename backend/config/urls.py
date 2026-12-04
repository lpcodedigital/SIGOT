"""Root URL configuration."""

from django.urls import include, path

from apps.core.reveal_views import RevealView
from config.views import health

urlpatterns = [
    path("api/v1/health/", health, name="health"),
    path("api/v1/auth/", include("apps.core.urls")),
    path("api/v1/reveal", RevealView.as_view(), name="reveal"),
]
