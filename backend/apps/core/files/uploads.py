"""Upload validation and image recompression (plan 03 §Archivos).

Only PDF, JPEG and PNG are accepted and the payload is capped at 5 MB. Images
are downscaled to at most 1920 px on the longest side and re-encoded (quality
80 for JPEG, lossless optimization for PNG) before they ever reach storage.
"""

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, UnidentifiedImageError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_IMAGE_DIMENSION = 1920
IMAGE_QUALITY = 80
ALLOWED_MIME = frozenset({"application/pdf", "image/jpeg", "image/jpg", "image/png"})


class UploadValidationError(Exception):
    """Raised when an uploaded file is missing, too large or of a rejected type."""


@dataclass(frozen=True)
class ProcessedUpload:
    """The stored bytes plus the mime type and extension derived from them."""

    content: bytes
    mime: str
    extension: str


def process_upload(uploaded_file) -> ProcessedUpload:
    """Validate ``uploaded_file`` and return the bytes to persist."""
    content = uploaded_file.read()
    if not content:
        raise UploadValidationError("El archivo está vacío.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise UploadValidationError("El archivo supera el límite de 5 MB.")

    mime = (getattr(uploaded_file, "content_type", "") or "").lower()
    if mime not in ALLOWED_MIME:
        raise UploadValidationError("Solo se permiten archivos PDF, JPG o PNG.")

    if mime == "application/pdf":
        if not content.startswith(b"%PDF"):
            raise UploadValidationError("El archivo no es un PDF válido.")
        return ProcessedUpload(content, "application/pdf", ".pdf")

    return _process_image(content)


def _process_image(content: bytes) -> ProcessedUpload:
    try:
        with Image.open(BytesIO(content)) as image:
            image.load()
            image_format = image.format
            if image_format == "JPEG":
                if image.mode not in ("RGB", "L"):
                    image = image.convert("RGB")
            elif image_format != "PNG":
                raise UploadValidationError("Solo se permiten imágenes JPG o PNG.")

            image.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION))

            output = BytesIO()
            if image_format == "JPEG":
                image.save(output, format="JPEG", quality=IMAGE_QUALITY, optimize=True)
                return ProcessedUpload(output.getvalue(), "image/jpeg", ".jpg")
            image.save(output, format="PNG", optimize=True)
            return ProcessedUpload(output.getvalue(), "image/png", ".png")
    except UnidentifiedImageError as exc:
        raise UploadValidationError("La imagen no es válida.") from exc
