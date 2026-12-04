"""Business services for the media directory (feature 04).

The archive/delete guard against open payment obligations lives behind a stable
interface so feature 05 (payments) can implement it without touching the API.
In feature 04 no obligations exist yet, so the service reports none.

Contact channels (phones, emails, social profiles) are rows of the generic app
linked polymorphically to a ``prensa.Contacto``; they carry no database-level
foreign key, so deleting a contact must clean them up explicitly.
"""

from django.contrib.contenttypes.models import ContentType

from apps.genericos.models import Correo, RedSocial, Telefono


def tiene_obligaciones_abiertas(medio) -> bool:
    """Return whether ``medio`` has pending or overdue payment obligations.

    Stable interface: feature 05 replaces this body. Archive and definitive
    deletion already call it, wiring the annex rule from the start.
    """
    return False


def eliminar_canales_contacto(contacto) -> None:
    """Delete the generic channels (phones/emails/social) of ``contacto``."""
    content_type = ContentType.objects.get_for_model(contacto)
    for model in (Telefono, Correo, RedSocial):
        model.objects.filter(
            content_type=content_type,
            object_id=str(contacto.id),
            organization_id=contacto.organization_id,
        ).delete()


def eliminar_canales_medio(medio) -> None:
    """Delete the generic channels of every contact of ``medio``.

    Must run before ``medio.delete()``: contacts cascade at the database level,
    but their polymorphic channels would otherwise be orphaned.
    """
    for contacto in medio.contactos.all():
        eliminar_canales_contacto(contacto)
