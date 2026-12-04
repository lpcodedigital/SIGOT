"""HTTP endpoint for the audited reveal of encrypted fields."""

from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response

from apps.core.permissions import CanReveal
from apps.core.reveal import RevealNotAllowed, reveal
from apps.core.views import TenantAPIView


class RevealView(TenantAPIView):
    """Return the clear-text value of an encrypted field and audit the access."""

    permission_classes = [CanReveal]

    def post(self, request):
        entidad = request.data.get("entidad")
        object_id = request.data.get("id")
        campo = request.data.get("campo")
        if not entidad or object_id in (None, "") or not campo:
            return Response({"detail": "entidad, id y campo son obligatorios."}, status=400)

        try:
            valor = reveal(
                entidad=entidad,
                object_id=object_id,
                campo=campo,
                organization=request.user.organization_id,
                user=request.user,
                ip=request.META.get("REMOTE_ADDR") or None,
            )
        except RevealNotAllowed as exc:
            return Response({"detail": str(exc)}, status=400)
        except ObjectDoesNotExist:
            return Response({"detail": "Registro no encontrado."}, status=404)

        return Response({"valor": valor}, status=200)
