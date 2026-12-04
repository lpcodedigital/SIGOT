"""Health check view."""

from django.conf import settings
from django.db import connection
from django.http import HttpRequest, JsonResponse


def health(request: HttpRequest) -> JsonResponse:
    """Return service status, database reachability and the app version."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        db_ok = True
    except Exception:
        db_ok = False

    payload = {
        "status": "ok" if db_ok else "error",
        "db": "ok" if db_ok else "error",
        "version": settings.VERSION,
    }
    return JsonResponse(payload, status=200 if db_ok else 503)
