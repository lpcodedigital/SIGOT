"""The :class:`FileStorage` interface and its factory."""

from abc import ABC, abstractmethod

from django.conf import settings
from django.utils.module_loading import import_string

from apps.core.files.signing import download_path


class FileStorage(ABC):
    """Backend-agnostic storage interface (plan 03 §Archivos).

    ``save``/``open``/``delete`` operate on a relative path owned by the
    caller; the backend never leaks absolute paths. ``signed_url`` returns a
    relative, time-limited download path (the same HMAC scheme for every
    backend).
    """

    @abstractmethod
    def save(self, path: str, content: bytes) -> None:
        """Persist ``content`` at the relative ``path``."""

    @abstractmethod
    def open(self, path: str) -> bytes:
        """Return the bytes stored at ``path``; raise ``FileNotFoundError`` if absent."""

    @abstractmethod
    def delete(self, path: str) -> None:
        """Remove ``path`` if it exists; never raise when absent."""

    def signed_url(self, *, file_id, organization_id, expires_in: int | None = None) -> str:
        """Return a relative, signed download path for ``file_id``."""
        return download_path(file_id, organization_id, expires_in)


def get_storage() -> FileStorage:
    """Instantiate the configured storage backend."""
    backend = getattr(settings, "FILE_STORAGE_CLASS", "apps.core.files.local.LocalFileStorage")
    return import_string(backend)()
