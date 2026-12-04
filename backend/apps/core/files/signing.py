"""HMAC signing for time-limited download URLs (plan 03 §Archivos).

The signature binds the file id, the owning organization and the expiration to
the application secret::

    sig = HMAC-SHA256(secret, f"{file_id}:{organization_id}:{exp}")

Because ``organization_id`` is part of the signed message, a URL minted for one
organization cannot be replayed against another (double control together with
the tenant-scoped lookup and RLS). The maximum TTL is hard-capped so a caller
cannot request a longer-lived link than the plan allows.
"""

import hashlib
import hmac
import time
from urllib.parse import urlencode

from django.conf import settings

MAX_URL_TTL_SECONDS = 300


def _secret() -> bytes:
    return settings.SECRET_KEY.encode("utf-8")


def _ttl() -> int:
    configured = int(getattr(settings, "FILE_URL_TTL_SECONDS", MAX_URL_TTL_SECONDS))
    return max(1, min(configured, MAX_URL_TTL_SECONDS))


def compute_signature(file_id, organization_id, exp: int, *, secret: str | None = None) -> str:
    """Return the hex HMAC for ``(file_id, organization_id, exp)``."""
    key = secret.encode("utf-8") if isinstance(secret, str) else _secret()
    message = f"{file_id}:{organization_id}:{exp}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def verify_signature(file_id, organization_id, exp: int, signature: str) -> bool:
    """Constant-time check of ``signature`` against the expected HMAC."""
    if not signature:
        return False
    expected = compute_signature(file_id, organization_id, exp)
    return hmac.compare_digest(expected, signature)


def signed_params(file_id, organization_id, expires_in: int | None = None) -> dict:
    """Return ``{"exp", "sig"}`` for a download link capped at five minutes."""
    if expires_in is None:
        expires_in = _ttl()
    expires_in = max(1, min(int(expires_in), _ttl()))
    exp = int(time.time()) + expires_in
    return {"exp": exp, "sig": compute_signature(file_id, organization_id, exp)}


def download_path(file_id, organization_id, expires_in: int | None = None) -> str:
    """Build the relative signed download path for ``file_id``."""
    params = signed_params(file_id, organization_id, expires_in)
    return f"/api/v1/files/{file_id}/download?{urlencode(params)}"
