"""Root URL configuration."""

from django.urls import include, path

from apps.core.files.views import StoredFileDownloadView, StoredFileUploadView
from apps.core.reveal_views import RevealView
from config.views import health

urlpatterns = [
    path("api/v1/health/", health, name="health"),
    path("api/v1/auth/", include("apps.core.urls")),
    path("api/v1/catalogos/", include("apps.catalogos.urls")),
    path("api/v1/genericos/", include("apps.genericos.urls")),
    path("api/v1/prensa/", include("apps.prensa.urls")),
    path("api/v1/reveal", RevealView.as_view(), name="reveal"),
    path("api/v1/files", StoredFileUploadView.as_view(), name="stored-file-upload"),
    path(
        "api/v1/files/<uuid:file_id>/download",
        StoredFileDownloadView.as_view(),
        name="stored-file-download",
    ),
]
