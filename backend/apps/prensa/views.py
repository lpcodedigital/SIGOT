"""DRF viewsets for the media directory (feature 04 TASK-02).

Every viewset inherits :class:`~apps.core.views.TenantAPIView` so requests run
scoped to the caller's organization. Listings hide archived media unless the
client asks for them with ``?archivado=``; the folio is assigned on create and
posture changes always append to the history.
"""

from django.db import transaction
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from apps.core.permissions import IsViewer
from apps.core.views import TenantAPIView
from apps.prensa.filters import MedioFilter
from apps.prensa.models import HistorialPostura, Medio, Rubro, TipoMedio
from apps.prensa.serializers import (
    CuentaBancariaSerializer,
    HistorialPosturaSerializer,
    MedioSerializer,
    RubroSerializer,
    TipoMedioSerializer,
)


class PrensaPagination(PageNumberPagination):
    """Standard page-number pagination with an optional page size."""

    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200


class _OrgScopedCatalogViewSet(TenantAPIView, ModelViewSet):
    """Org-scoped, editable catalog (``TipoMedio``/``Rubro``)."""

    permission_classes = [IsViewer]
    pagination_class = PrensaPagination

    def perform_create(self, serializer):
        serializer.save(organization_id=self.request.user.organization_id)


class TipoMedioViewSet(_OrgScopedCatalogViewSet):
    queryset = TipoMedio.objects.all()
    serializer_class = TipoMedioSerializer


class RubroViewSet(_OrgScopedCatalogViewSet):
    queryset = Rubro.objects.all()
    serializer_class = RubroSerializer


class MedioViewSet(TenantAPIView, ModelViewSet):
    """CRUD for media outlets, plus posture/history and nested bank accounts."""

    queryset = Medio.objects.select_related(
        "tipo_medio", "rubro", "responsable", "municipio", "localidad"
    ).all()
    serializer_class = MedioSerializer
    permission_classes = [IsViewer]
    pagination_class = PrensaPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = MedioFilter

    def filter_queryset(self, queryset):
        if self.action == "list" and "archivado" not in self.request.query_params:
            queryset = queryset.filter(archivado=False)
        return super().filter_queryset(queryset)

    @action(detail=True, methods=["post"])
    def postura(self, request, pk=None):
        medio = self.get_object()
        nueva = request.data.get("postura")
        nota = request.data.get("nota", "")
        if nueva not in Medio.Postura.values:
            raise ValidationError({"postura": "Postura inválida."})
        if nueva == medio.postura:
            raise ValidationError({"postura": "El medio ya tiene esa postura."})

        with transaction.atomic():
            anterior = medio.postura
            medio.postura = nueva
            medio.save(update_fields=["postura", "updated_at"])
            HistorialPostura.objects.create(
                organization_id=medio.organization_id,
                medio=medio,
                anterior=anterior,
                nueva=nueva,
                nota=nota or "",
                usuario=request.user,
            )

        return Response(self.get_serializer(medio).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="historial-postura")
    def historial_postura(self, request, pk=None):
        medio = self.get_object()
        queryset = medio.historial_posturas.all()
        page = self.paginate_queryset(queryset)
        serializer = HistorialPosturaSerializer(
            page if page is not None else queryset,
            many=True,
            context=self.get_serializer_context(),
        )
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    def _cuenta_context(self, medio):
        context = self.get_serializer_context()
        context["medio"] = medio
        context["organization_id"] = medio.organization_id
        return context

    @action(detail=True, methods=["get", "post"], url_path="cuentas")
    def cuentas(self, request, pk=None):
        medio = self.get_object()

        if request.method == "GET":
            queryset = medio.cuentas_bancarias.all()
            page = self.paginate_queryset(queryset)
            serializer = CuentaBancariaSerializer(
                page if page is not None else queryset,
                many=True,
                context=self._cuenta_context(medio),
            )
            if page is not None:
                return self.get_paginated_response(serializer.data)
            return Response(serializer.data)

        serializer = CuentaBancariaSerializer(
            data=request.data, context=self._cuenta_context(medio)
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(medio=medio, organization_id=medio.organization_id)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["get", "put", "patch", "delete"],
        url_path=r"cuentas/(?P<cuenta_id>[^/.]+)",
    )
    def cuenta_detalle(self, request, pk=None, cuenta_id=None):
        medio = self.get_object()
        cuenta = get_object_or_404(medio.cuentas_bancarias.all(), pk=cuenta_id)

        if request.method == "GET":
            serializer = CuentaBancariaSerializer(cuenta, context=self._cuenta_context(medio))
            return Response(serializer.data)

        if request.method == "DELETE":
            cuenta.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = CuentaBancariaSerializer(
            cuenta,
            data=request.data,
            partial=request.method == "PATCH",
            context=self._cuenta_context(medio),
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado definitivo se habilita en TASK-03."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )
