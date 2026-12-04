"""File storage abstraction (plan 03-core-soporte §Archivos).

Consumers depend on :class:`~apps.core.files.base.FileStorage`, never on a
concrete backend. Replacing local disk with MinIO/R2/NAS is a new
implementation of the interface plus a settings change, with zero changes to
callers.
"""

from apps.core.files.base import FileStorage, get_storage

__all__ = ["FileStorage", "get_storage"]
