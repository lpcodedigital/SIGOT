"""Local-disk storage backend rooted outside STATIC/MEDIA (plan 03 §Archivos)."""

from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.core.files.base import FileStorage


class LocalFileStorage(FileStorage):
    """Store files under ``settings.FILES_STORAGE_ROOT``."""

    def __init__(self, root: str | None = None) -> None:
        configured = root if root is not None else getattr(settings, "FILES_STORAGE_ROOT", "")
        if not configured:
            raise ImproperlyConfigured(
                "FILES_STORAGE_ROOT no está configurado; no hay dónde guardar archivos."
            )
        self.root = Path(configured)

    def _resolve(self, path: str) -> Path:
        """Join ``path`` under the root, rejecting traversal outside it."""
        root = self.root.resolve()
        candidate = (root / path).resolve()
        if candidate != root and root not in candidate.parents:
            raise ValueError("Ruta fuera del almacenamiento.")
        return candidate

    def save(self, path: str, content: bytes) -> None:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def open(self, path: str) -> bytes:
        return self._resolve(path).read_bytes()

    def delete(self, path: str) -> None:
        self._resolve(path).unlink(missing_ok=True)
