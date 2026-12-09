"""Media directory models (feature 04, plan §Modelos).

Every table is tenant-scoped: it carries an ``organization`` foreign key and the
migration applies the standard ``org_isolation`` row-level security policy
(ENABLE + FORCE). ``HistorialPostura`` is append-only: the migration revokes
``UPDATE``/``DELETE`` from the runtime role, mirroring ``core_audit_log``.

Own catalogs (``TipoMedio`` and ``Rubro``) are also org-scoped and editable.
``TipoMedio`` ships five default values per organization; ``seed_defaults``
loads them idempotently (the API/seed layers call it when an org starts).
"""

import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction

from apps.core.fields import EncryptedTextField
from apps.core.managers import OrganizationManager

FOLIO_PREFIX = "MED-"


def format_folio(numero: int) -> str:
    """Return the human folio for a sequence number, e.g. ``MED-0001``."""
    return f"{FOLIO_PREFIX}{numero:04d}"


class TipoMedio(models.Model):
    """Org-scoped, editable media type catalog."""

    DEFAULTS = ("Periódico", "Revista", "Radio", "Televisión", "Portal digital")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="tipos_medio"
    )
    nombre = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["nombre"]
        verbose_name = "tipo de medio"
        verbose_name_plural = "tipos de medio"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "nombre"], name="prensa_tipomedio_org_nombre_uniq"
            )
        ]

    def __str__(self) -> str:
        return self.nombre

    @classmethod
    def seed_defaults(cls, organization) -> list[TipoMedio]:
        """Create the five default types for ``organization`` if missing."""
        created = []
        for nombre in cls.DEFAULTS:
            obj, was_created = cls.objects.get_or_create(organization=organization, nombre=nombre)
            if was_created:
                created.append(obj)
        return created


class Rubro(models.Model):
    """Org-scoped, editable media category catalog."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="rubros"
    )
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["nombre"]
        verbose_name = "rubro"
        verbose_name_plural = "rubros"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "nombre"], name="prensa_rubro_org_nombre_uniq"
            )
        ]

    def __str__(self) -> str:
        return self.nombre


class Medio(models.Model):
    """A media outlet in the directory. Folio is unique per organization."""

    class Postura(models.TextChoices):
        A_FAVOR = "a_favor", "A favor"
        NEUTRAL = "neutral", "Neutral"
        EN_CONTRA = "en_contra", "En contra"

    class Estatus(models.TextChoices):
        ACTIVO = "activo", "Activo"
        PROSPECTO = "prospecto", "Prospecto"
        SIN_CONVENIO = "sin_convenio", "Sin convenio"
        TERMINADO = "terminado", "Terminado"

    class Recurrencia(models.TextChoices):
        UNA_VEZ = "una_vez", "Una vez"
        MENSUAL = "mensual", "Mensual"
        BIMESTRAL = "bimestral", "Bimestral"
        TRIMESTRAL = "trimestral", "Trimestral"
        SEMESTRAL = "semestral", "Semestral"
        ANUAL = "anual", "Anual"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="medios"
    )
    folio = models.CharField(max_length=20)
    nombre = models.CharField(max_length=255)
    tipo_medio = models.ForeignKey(TipoMedio, on_delete=models.PROTECT, related_name="medios")
    rubro = models.ForeignKey(
        Rubro, on_delete=models.PROTECT, null=True, blank=True, related_name="medios"
    )
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="medios_responsable"
    )
    municipio = models.ForeignKey(
        "catalogos.GeoMunicipio", on_delete=models.PROTECT, related_name="medios"
    )
    localidad = models.ForeignKey(
        "catalogos.GeoLocalidad",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="medios",
    )
    postura = models.CharField(max_length=10, choices=Postura.choices, default=Postura.NEUTRAL)
    estatus = models.CharField(max_length=20, choices=Estatus.choices, default=Estatus.PROSPECTO)
    monto_base = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    dia_pago = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
    )
    recurrencia = models.CharField(
        max_length=20, choices=Recurrencia.choices, default=Recurrencia.MENSUAL
    )
    mes_inicio = models.DateField(null=True, blank=True)
    archivado = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["folio"]
        verbose_name = "medio"
        verbose_name_plural = "medios"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "folio"], name="prensa_medio_org_folio_uniq"
            )
        ]
        indexes = [
            models.Index(fields=["organization", "archivado"], name="prensa_medio_org_arch_idx")
        ]

    def __str__(self) -> str:
        return f"{self.folio} {self.nombre}"


class FolioSeq(models.Model):
    """Per-organization folio counter, locked on assignment (plan §FolioSeq)."""

    organization = models.OneToOneField(
        "core.Organization", on_delete=models.PROTECT, related_name="folio_seq"
    )
    ultimo_numero = models.PositiveIntegerField(default=0)

    objects = OrganizationManager()

    class Meta:
        verbose_name = "secuencia de folio"
        verbose_name_plural = "secuencias de folio"

    def __str__(self) -> str:
        return f"{self.organization_id}: {self.ultimo_numero}"

    @classmethod
    def siguiente(cls, organization) -> int:
        """Reserve and return the next folio number for ``organization``.

        Must run inside a transaction: ``SELECT ... FOR UPDATE`` serializes
        concurrent assignments for the same organization. Different
        organizations keep independent sequences.
        """
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(organization=organization)
            seq.ultimo_numero += 1
            seq.save(update_fields=["ultimo_numero"])
            return seq.ultimo_numero

    @classmethod
    def siguiente_folio(cls, organization) -> str:
        """Return the next folio already formatted (``MED-0001``)."""
        return format_folio(cls.siguiente(organization))


class HistorialPostura(models.Model):
    """Append-only posture change log (plan §HistorialPostura)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="historial_posturas"
    )
    medio = models.ForeignKey(Medio, on_delete=models.CASCADE, related_name="historial_posturas")
    anterior = models.CharField(max_length=10, choices=Medio.Postura.choices)
    nueva = models.CharField(max_length=10, choices=Medio.Postura.choices)
    nota = models.TextField(blank=True, default="")
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="historial_posturas",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "cambio de postura"
        verbose_name_plural = "historial de posturas"
        indexes = [
            models.Index(fields=["medio", "-created_at"], name="prensa_hist_medio_created_idx")
        ]

    def __str__(self) -> str:
        return f"{self.medio_id}: {self.anterior} -> {self.nueva}"


class Contacto(models.Model):
    """A person of contact for a media outlet (phones/emails via ``genericos``)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="contactos_prensa"
    )
    medio = models.ForeignKey(Medio, on_delete=models.CASCADE, related_name="contactos")
    nombre = models.CharField(max_length=255)
    principal = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["-principal", "nombre"]
        verbose_name = "contacto"
        verbose_name_plural = "contactos"
        constraints = [
            models.UniqueConstraint(
                fields=["medio"],
                condition=models.Q(principal=True),
                name="prensa_contacto_principal_uniq",
            )
        ]

    def __str__(self) -> str:
        return self.nombre


class CuentaBancaria(models.Model):
    """A media outlet bank account, with CLABE/card encrypted at rest."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="cuentas_bancarias"
    )
    medio = models.ForeignKey(Medio, on_delete=models.CASCADE, related_name="cuentas_bancarias")
    banco = models.ForeignKey(
        "catalogos.Banco", on_delete=models.PROTECT, related_name="cuentas_bancarias"
    )
    titular = models.CharField(max_length=255)
    rfc = models.CharField(max_length=13, null=True, blank=True)
    clabe = EncryptedTextField()
    clabe_last4 = models.CharField(max_length=4, blank=True, default="")
    tarjeta = EncryptedTextField(null=True, blank=True)
    principal = models.BooleanField(default=False)
    activa = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrganizationManager()

    class Meta:
        ordering = ["-principal", "-created_at"]
        verbose_name = "cuenta bancaria"
        verbose_name_plural = "cuentas bancarias"
        constraints = [
            models.UniqueConstraint(
                fields=["medio"],
                condition=models.Q(principal=True),
                name="prensa_cuenta_principal_uniq",
            )
        ]

    def __str__(self) -> str:
        return f"{self.banco_id} {self.clabe_last4}"

    def save(self, *args, **kwargs):
        if self.clabe:
            self.clabe_last4 = self.clabe[-4:]
        super().save(*args, **kwargs)
