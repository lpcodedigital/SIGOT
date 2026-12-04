"""Media directory routes, mounted under ``/api/v1/prensa/``."""

from rest_framework.routers import SimpleRouter

from apps.prensa.views import MedioViewSet, RubroViewSet, TipoMedioViewSet

router = SimpleRouter()
router.register("medios", MedioViewSet, basename="prensa-medio")
router.register("tipos-medio", TipoMedioViewSet, basename="prensa-tipo-medio")
router.register("rubros", RubroViewSet, basename="prensa-rubro")

urlpatterns = router.urls
