"""Media directory routes, mounted under ``/api/v1/prensa/``."""

from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.prensa.views import (
    MedioViewSet,
    ReasignarResponsableView,
    RubroViewSet,
    TipoMedioViewSet,
)

router = SimpleRouter()
router.register("medios", MedioViewSet, basename="prensa-medio")
router.register("tipos-medio", TipoMedioViewSet, basename="prensa-tipo-medio")
router.register("rubros", RubroViewSet, basename="prensa-rubro")

urlpatterns = [
    path(
        "reasignar-responsable",
        ReasignarResponsableView.as_view(),
        name="prensa-reasignar-responsable",
    ),
    *router.urls,
]
