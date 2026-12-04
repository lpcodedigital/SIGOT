"""HTTP endpoints for ``StoredFile``: upload and signed download (plan 03)."""

import hashlib
import time
import uuid
from io import BytesIO
from pathlib import PurePosixPath

from django.http import FileResponse
from rest_framework.response import Response

from apps.core.files.base import get_storage
from apps.core.files.signing import verify_signature
from apps.core.files.uploads import UploadValidationError, process_upload
from apps.core.models import StoredFile
from apps.core.permissions import IsEditor, IsViewer
from apps.core.views import TenantAPIView


class StoredFileUploadView(TenantAPIView):
    """Persist an uploaded file for the caller's organization."""

    permission_classes = [IsEditor]

    def post(self, request):
        uploaded = request.FILES.get("archivo")
        if uploaded is None:
            return Response({"detail": "Falta el archivo."}, status=400)

        try:
            processed = process_upload(uploaded)
        except UploadValidationError as exc:
            return Response({"detail": str(exc)}, status=400)

        organization_id = request.user.organization_id
        nombre_original = (PurePosixPath(uploaded.name).name or "archivo")[:255]
        relative_path = f"{organization_id}/{uuid.uuid4().hex}{processed.extension}"
        digest = hashlib.sha256(processed.content).hexdigest()

        storage = get_storage()
        storage.save(relative_path, processed.content)
        try:
            stored = StoredFile.objects.create(
                organization_id=organization_id,
                path=relative_path,
                nombre_original=nombre_original,
                mime=processed.mime,
                tamano=len(processed.content),
                sha256=digest,
                subido_por=request.user,
            )
        except Exception:
            storage.delete(relative_path)
            raise

        return Response(
            {
                "id": str(stored.id),
                "nombre_original": stored.nombre_original,
                "mime": stored.mime,
                "tamano": stored.tamano,
                "sha256": stored.sha256,
                "download_url": storage.signed_url(
                    file_id=stored.id, organization_id=organization_id
                ),
            },
            status=201,
        )


class StoredFileDownloadView(TenantAPIView):
    """Serve a file only through a valid, unexpired, same-organization URL."""

    permission_classes = [IsViewer]

    def get(self, request, file_id):
        exp_raw = request.query_params.get("exp")
        signature = request.query_params.get("sig")
        if not exp_raw or not signature:
            return Response({"detail": "Se requiere una URL firmada."}, status=403)

        try:
            exp = int(exp_raw)
        except TypeError, ValueError:
            return Response({"detail": "Firma inválida."}, status=403)

        organization_id = request.user.organization_id
        if exp < int(time.time()):
            return Response({"detail": "La URL expiró."}, status=410)
        if not verify_signature(file_id, organization_id, exp, signature):
            return Response({"detail": "Firma inválida."}, status=403)

        try:
            stored = StoredFile.objects.get(pk=file_id, organization_id=organization_id)
        except StoredFile.DoesNotExist:
            return Response({"detail": "Archivo no encontrado."}, status=404)

        try:
            content = get_storage().open(stored.path)
        except FileNotFoundError:
            return Response({"detail": "Archivo no encontrado."}, status=404)

        return FileResponse(
            BytesIO(content),
            content_type=stored.mime,
            as_attachment=True,
            filename=stored.nombre_original,
        )
