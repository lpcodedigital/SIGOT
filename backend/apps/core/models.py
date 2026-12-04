"""Core domain models: organizations, users and (later) the audit log."""

import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.managers import OrganizationManager

REGLA_CUADRE_CHOICES = ("bloqueo", "advertencia")
CONFIG_KEYS = frozenset({"regla_cuadre", "estado_parcial"})


class Organization(models.Model):
    """A tenant. Row-level security is enforced on this table by migration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100, unique=True)
    config = models.JSONField(default=dict)
    activa = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["nombre"]
        verbose_name = "organización"
        verbose_name_plural = "organizaciones"

    def __str__(self) -> str:
        return self.nombre

    def clean(self) -> None:
        super().clean()
        if not isinstance(self.config, dict):
            raise ValidationError({"config": "La configuración debe ser un objeto JSON."})

        unknown = set(self.config) - CONFIG_KEYS
        if unknown:
            raise ValidationError(
                {"config": f"Claves desconocidas en la configuración: {sorted(unknown)}."}
            )

        if (
            "regla_cuadre" in self.config
            and self.config["regla_cuadre"] not in REGLA_CUADRE_CHOICES
        ):
            raise ValidationError(
                {"config": (f"regla_cuadre debe ser uno de: {', '.join(REGLA_CUADRE_CHOICES)}.")}
            )

        if "estado_parcial" in self.config and not isinstance(self.config["estado_parcial"], bool):
            raise ValidationError({"config": "estado_parcial debe ser booleano."})


class UserManager(OrganizationManager, BaseUserManager):
    """Manager for the custom email-based user model, scoped by tenant."""

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        if not email:
            raise ValueError("El email es obligatorio.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Minimal custom user bound to an organization. Auth arrives in feature 02."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        EDITOR = "editor", "Editor"
        VISOR = "visor", "Visor"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="users")
    role = models.CharField(max_length=10, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        ordering = ["email"]
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self) -> str:
        return self.email


class Invitation(models.Model):
    """Single-use, time-limited invitation to join an organization.

    Only the SHA-256 hash of the token is persisted. The clear-text token is
    shown exactly once by the ``create_invitation`` command and never stored, so
    a database leak cannot be replayed.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="invitations"
    )
    email = models.EmailField()
    role = models.CharField(max_length=10, choices=User.Role.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        "core.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_invitations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "invitación"
        verbose_name_plural = "invitaciones"

    def __str__(self) -> str:
        return f"{self.email} ({self.organization_id})"

    @property
    def is_usable(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()


class StoredFile(models.Model):
    """Metadata for a file kept outside the public web root (plan 03 §Archivos).

    The binary lives in the configured ``FileStorage``; this row keeps only the
    relative path and integrity metadata. Row-level security isolates it per
    organization, and downloads require a signed, same-organization URL.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="stored_files"
    )
    path = models.CharField(max_length=500)
    nombre_original = models.CharField(max_length=255)
    mime = models.CharField(max_length=100)
    tamano = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    subido_por = models.ForeignKey(
        "core.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_files",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "archivo"
        verbose_name_plural = "archivos"
        indexes = [
            models.Index(fields=["organization", "-created_at"], name="core_storedfile_org_idx")
        ]

    def __str__(self) -> str:
        return self.nombre_original


class AuditLog(models.Model):
    """Append-only audit trail with a per-organization hash chain.

    Rows are written exclusively through ``apps.core.audit.log`` (the single
    write path). The migration revokes UPDATE/DELETE from the runtime role, so
    the chain cannot be rewritten once persisted.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="audit_logs"
    )
    user = models.ForeignKey(
        "core.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    accion = models.CharField(max_length=100)
    entidad = models.CharField(max_length=100)
    entity_id = models.CharField(max_length=100, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    prev_hash = models.CharField(max_length=64)
    hash = models.CharField(max_length=64, unique=True)

    class Meta:
        db_table = "core_audit_log"
        ordering = ["-id"]
        verbose_name = "registro de auditoría"
        verbose_name_plural = "registros de auditoría"
        indexes = [
            models.Index(
                fields=["organization", "-created_at"], name="core_audit_log_org_created_idx"
            )
        ]

    def __str__(self) -> str:
        return f"{self.accion} {self.entidad} ({self.organization_id})"
