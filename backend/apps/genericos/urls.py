"""Generic contact routes, mounted under ``/api/v1/genericos/``."""

from rest_framework.routers import SimpleRouter

from apps.genericos.views import CorreoViewSet, RedSocialViewSet, TelefonoViewSet

router = SimpleRouter()
router.register("telefonos", TelefonoViewSet, basename="generico-telefono")
router.register("correos", CorreoViewSet, basename="generico-correo")
router.register("redes-sociales", RedSocialViewSet, basename="generico-red-social")

urlpatterns = router.urls
