"""Helpers for single-use invitation tokens (feature 02-core-auth).

The clear-text token is generated with a cryptographically secure source and is
never stored: only its SHA-256 hex digest reaches the database.
"""

import hashlib
import secrets

INVITATION_TTL_HOURS = 72


def generate_token() -> str:
    """Return a new URL-safe clear-text invitation token."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Return the SHA-256 hex digest used to persist an invitation token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
