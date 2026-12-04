"""Reusable encryption field backed by Fernet/MultiFernet (plan 03 §Cifrado).

Values are persisted with the ``enc:v1:`` prefix so the at-rest format is
versioned. The first key in ``settings.FERNET_KEYS`` encrypts; every key in the
list can decrypt, which enables rotation without downtime.

Equality lookups are not supported: Fernet uses a random IV on every call, so
``Model.objects.filter(campo="...")`` can never match the stored ciphertext.
Mask the value for display with :func:`mask_value`.
"""

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models

ENCRYPTED_PREFIX = "enc:v1:"
MASK_CHAR = "*"
MASK_LENGTH = 14
MASK_VISIBLE_CHARS = 4


def _keys() -> list[bytes]:
    keys = getattr(settings, "FERNET_KEYS", None) or []
    return [key.encode("utf-8") if isinstance(key, str) else key for key in keys]


def _fernet() -> MultiFernet:
    keys = _keys()
    if not keys:
        raise ImproperlyConfigured(
            "FERNET_KEYS no está configurado; no se puede cifrar ni descifrar."
        )
    return MultiFernet([Fernet(key) for key in keys])


def encrypt_value(value: str) -> str:
    """Return ``enc:v1:`` + the Fernet token for ``value``."""
    token = _fernet().encrypt(value.encode("utf-8")).decode("ascii")
    return ENCRYPTED_PREFIX + token


def decrypt_value(value: str) -> str:
    """Return the clear-text value for a stored ``enc:v1:`` token."""
    token = value[len(ENCRYPTED_PREFIX) :]
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("No se pudo descifrar el valor cifrado.") from exc


def mask_value(value: str | None) -> str | None:
    """Return the default masked form, e.g. ``**************1234``."""
    if value is None:
        return None
    return MASK_CHAR * MASK_LENGTH + value[-MASK_VISIBLE_CHARS:]


class EncryptedTextField(models.TextField):
    """Text field that encrypts on write and decrypts on read."""

    def from_db_value(self, value, expression, connection):
        if not isinstance(value, str) or not value.startswith(ENCRYPTED_PREFIX):
            return value
        return decrypt_value(value)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if not isinstance(value, str) or not value:
            return value
        if value.startswith(ENCRYPTED_PREFIX):
            return value
        return encrypt_value(value)
