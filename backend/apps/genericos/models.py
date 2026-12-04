"""Generic, org-scoped contact modules (plan 03 §Genéricos).

``Telefono``, ``Correo`` and ``RedSocial`` attach to *any* model through a
polymorphic owner (``content_type`` + ``object_id``), so future modules (Prensa,
etc.) reuse them without new tables. Every row belongs to one organization and
is protected by the standard ``org_isolation`` row-level security policy.

At most one row per owner may be ``principal``; the rule is enforced both by a
partial unique constraint in PostgreSQL and by the serializer (friendly 400).
"""

import uuid

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from apps.core.managers import OrganizationManager
from apps.core.models import Organization


class ContactoBase(models.Model):
    """Fields shared by every generic contact module."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="+")
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.CharField(max_length=64)
    activo = models.BooleanField(default=True)
    principal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.content_type_id}:{self.object_id}"


class Telefono(ContactoBase):
    """Phone number attached to an owner."""

    class Tipo(models.TextChoices):
        CASA = "casa", "Casa"
        CELULAR = "celular", "Celular"

    codigo_pais = models.CharField(max_length=5, default="+52")
    numero = models.CharField(max_length=30)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.CELULAR)
    proveedor = models.CharField(max_length=100, blank=True, default="")
    whatsapp = models.BooleanField(default=False)

    owner = GenericForeignKey("content_type", "object_id")

    class Meta(ContactoBase.Meta):
        verbose_name = "teléfono"
        verbose_name_plural = "teléfonos"
        indexes = [
            models.Index(
                fields=["organization", "content_type", "object_id"],
                name="genericos_tel_owner_idx",
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                condition=models.Q(principal=True),
                name="genericos_telefono_principal_uniq",
            )
        ]

    def __str__(self) -> str:
        return f"{self.codigo_pais}{self.numero}"


class Correo(ContactoBase):
    """Email address attached to an owner."""

    class Dominio(models.TextChoices):
        GMAIL = "gmail", "Gmail"
        HOTMAIL = "hotmail", "Hotmail"
        OUTLOOK = "outlook", "Outlook"
        YAHOO = "yahoo", "Yahoo"
        OTRO = "otro", "Otro"

    usuario = models.CharField(max_length=150)
    dominio = models.CharField(max_length=20, choices=Dominio.choices, default=Dominio.GMAIL)
    dominio_otro = models.CharField(max_length=100, null=True, blank=True)

    owner = GenericForeignKey("content_type", "object_id")

    class Meta(ContactoBase.Meta):
        verbose_name = "correo"
        verbose_name_plural = "correos"
        indexes = [
            models.Index(
                fields=["organization", "content_type", "object_id"],
                name="genericos_mail_owner_idx",
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                condition=models.Q(principal=True),
                name="genericos_correo_principal_uniq",
            )
        ]

    def __str__(self) -> str:
        dominio = self.dominio_otro if self.dominio == self.Dominio.OTRO else self.dominio
        return f"{self.usuario}@{dominio}"


class RedSocial(ContactoBase):
    """Social network profile or website attached to an owner."""

    class Tipo(models.TextChoices):
        FACEBOOK = "facebook", "Facebook"
        INSTAGRAM = "instagram", "Instagram"
        X = "x", "X"
        TIKTOK = "tiktok", "TikTok"
        YOUTUBE = "youtube", "YouTube"
        SITIO_WEB = "sitio_web", "Sitio web"
        OTRA = "otra", "Otra"

    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    url_o_usuario = models.CharField(max_length=255)

    owner = GenericForeignKey("content_type", "object_id")

    class Meta(ContactoBase.Meta):
        verbose_name = "red social"
        verbose_name_plural = "redes sociales"
        indexes = [
            models.Index(
                fields=["organization", "content_type", "object_id"],
                name="genericos_red_owner_idx",
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                condition=models.Q(principal=True),
                name="genericos_redsocial_principal_uniq",
            )
        ]

    def __str__(self) -> str:
        return f"{self.tipo}: {self.url_o_usuario}"
