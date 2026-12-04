"""Shared catalog routes, mounted under ``/api/v1/catalogos/``."""

from rest_framework.routers import SimpleRouter

from apps.catalogos.views import (
    BancoViewSet,
    GeoEstadoViewSet,
    GeoLocalidadViewSet,
    GeoMunicipioViewSet,
)

router = SimpleRouter()
router.register("bancos", BancoViewSet, basename="catalogo-banco")
router.register("estados", GeoEstadoViewSet, basename="catalogo-estado")
router.register("municipios", GeoMunicipioViewSet, basename="catalogo-municipio")
router.register("localidades", GeoLocalidadViewSet, basename="catalogo-localidad")

urlpatterns = router.urls
