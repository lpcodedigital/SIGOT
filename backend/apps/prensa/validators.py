"""Value validators for the media directory (feature 04 TASK-02).

The CLABE check digit uses the official Banxico weighted sum: the first 17
digits are multiplied by the repeating weights ``3, 7, 1`` and the last digit is
``(10 - sum % 10) % 10``.
"""

from django.core.exceptions import ValidationError

CLABE_LENGTH = 18
CLABE_WEIGHTS = (3, 7, 1)


def clabe_check_digit(prefix: str) -> int:
    """Return the check digit for the 17-digit CLABE ``prefix``."""
    total = sum(int(digit) * CLABE_WEIGHTS[index % 3] for index, digit in enumerate(prefix))
    return (10 - total % 10) % 10


def validar_clabe(value: str) -> str:
    """Validate an 18-digit CLABE and return it unchanged.

    Raises :class:`~django.core.exceptions.ValidationError` when the length, the
    digits or the check digit are wrong.
    """
    value = "" if value is None else str(value).strip()
    if not value.isdigit() or len(value) != CLABE_LENGTH:
        raise ValidationError("La CLABE debe tener 18 dígitos.")
    if int(value[-1]) != clabe_check_digit(value[:17]):
        raise ValidationError("La CLABE tiene un dígito verificador inválido.")
    return value


def validar_tarjeta(value: str) -> str:
    """Validate an optional card number: digits only, 15 to 19 of them."""
    value = "" if value is None else str(value).strip()
    if not value.isdigit() or not 15 <= len(value) <= 19:
        raise ValidationError("El número de tarjeta debe tener entre 15 y 19 dígitos.")
    return value
