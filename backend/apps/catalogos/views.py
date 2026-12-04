"""Read-only DRF viewsets for the shared catalogs (CA-03).

They are shared across tenants, so they do not require a tenant context and do
not set one. ``ReadOnlyModelViewSet`` only exposes ``list``/``retrieve``; any
``POST``/``PUT``/``PATCH``/``DELETE`` returns ``405`` and the database role has
no write privileges either (defense in depth).
"""

from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.catalogos.models import Banco, GeoEstado, GeoLocalidad, GeoMunicipio
from apps.catalogos.serializers import (
    BancoSerializer,
    GeoEstadoSerializer,
    GeoLocalidadSerializer,
    GeoMunicipioSerializer,
)


class _SharedCatalogViewSet(ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]


class BancoViewSet(_SharedCatalogViewSet):
    queryset = Banco.objects.all()
    serializer_class = BancoSerializer


class GeoEstadoViewSet(_SharedCatalogViewSet):
    queryset = GeoEstado.objects.all()
    serializer_class = GeoEstadoSerializer


class GeoMunicipioViewSet(_SharedCatalogViewSet):
    queryset = GeoMunicipio.objects.all()
    serializer_class = GeoMunicipioSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        estado = self.request.query_params.get("estado")
        if estado:
            queryset = queryset.filter(estado_id=estado)
        return queryset


class GeoLocalidadViewSet(_SharedCatalogViewSet):
    queryset = GeoLocalidad.objects.all()
    serializer_class = GeoLocalidadSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        municipio = self.request.query_params.get("municipio")
        if municipio:
            queryset = queryset.filter(municipio_id=municipio)
        return queryset
