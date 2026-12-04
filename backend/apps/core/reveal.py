"""Audited reveal of encrypted fields (plan 03 §Cifrado).

The endpoint receives ``{entidad, id, campo}`` where ``entidad`` is a model
reference such as ``"prensa.CuentaBancaria"``. Only a tenant-scoped model (it
must have an ``organization`` FK) whose ``campo`` is an
:class:`~apps.core.fields.EncryptedTextField` may be revealed; everything else
is rejected before touching the database. The lookup is scoped to the caller's
organization in addition to RLS (double control).
"""

from django.apps import apps
from django.core.exceptions import FieldDoesNotExist

from apps.core import audit
from apps.core.fields import EncryptedTextField

AUDIT_ACCION_REVEAL = "revelar"


class RevealNotAllowed(Exception):
    """Raised when the requested entity or field cannot be revealed."""


def _resolve_model(entidad: str):
    if not isinstance(entidad, str) or "." not in entidad:
        raise RevealNotAllowed("Entidad inválida.")
    app_label, model_name = entidad.split(".", 1)
    if not app_label or not model_name:
        raise RevealNotAllowed("Entidad inválida.")

    try:
        model = apps.get_model(app_label, model_name)
    except LookupError as exc:
        raise RevealNotAllowed("Entidad desconocida.") from exc
    if model is None:
        raise RevealNotAllowed("Entidad desconocida.")

    try:
        model._meta.get_field("organization")
    except FieldDoesNotExist as exc:
        raise RevealNotAllowed("Entidad no revelable.") from exc

    return model


def reveal(*, entidad, object_id, campo, organization, user, ip=None) -> str:
    """Return the clear-text ``campo`` of one record and append an audit entry."""
    model = _resolve_model(entidad)

    try:
        field = model._meta.get_field(campo)
    except FieldDoesNotExist as exc:
        raise RevealNotAllowed("Campo desconocido.") from exc
    if not isinstance(field, EncryptedTextField):
        raise RevealNotAllowed("El campo no es revelable.")

    obj = model.objects.get(pk=object_id, organization_id=organization)
    value = getattr(obj, campo)

    audit.log(
        AUDIT_ACCION_REVEAL,
        entidad,
        organization=organization,
        user=user,
        entity_id=str(obj.pk),
        payload={"campo": campo},
        ip=ip,
    )
    return value
