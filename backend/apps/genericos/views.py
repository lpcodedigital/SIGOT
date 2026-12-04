"""Generic DRF viewsets for the contact modules (feature 03 TASK-04).

Every viewset reuses :class:`~apps.core.views.TenantAPIView` for the tenant
context (``SET LOCAL app.current_org_id`` + thread-local) and the scoped
manager, so lists fail closed and rows from other organizations are invisible
even before row-level security kicks in. ``IsViewer`` lets viewers read while
only admins/editors write, matching the rest of the business API.
"""

from rest_framework.viewsets import ModelViewSet

from apps.core.permissions import IsViewer
from apps.core.views import TenantAPIView
from apps.genericos.models import Correo, RedSocial, Telefono
from apps.genericos.serializers import (
    CorreoSerializer,
    RedSocialSerializer,
    TelefonoSerializer,
    resolve_content_type,
)


class ContactoViewSet(TenantAPIView, ModelViewSet):
    """Base viewset: tenant scoping plus optional owner filtering."""

    permission_classes = [IsViewer]

    def get_queryset(self):
        queryset = super().get_queryset()
        content_type = self.request.query_params.get("content_type")
        if content_type:
            resolved = resolve_content_type(content_type)
            queryset = queryset.filter(content_type=resolved) if resolved else queryset.none()
        object_id = self.request.query_params.get("object_id")
        if object_id:
            queryset = queryset.filter(object_id=str(object_id))
        return queryset


class TelefonoViewSet(ContactoViewSet):
    queryset = Telefono.objects.all()
    serializer_class = TelefonoSerializer


class CorreoViewSet(ContactoViewSet):
    queryset = Correo.objects.all()
    serializer_class = CorreoSerializer


class RedSocialViewSet(ContactoViewSet):
    queryset = RedSocial.objects.all()
    serializer_class = RedSocialSerializer
