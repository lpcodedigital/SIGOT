"""Shared, read-only catalogs (plan 03 §Catálogos compartidos).

These tables are NOT tenant-scoped: every organization reads the same banks and
geography. The migration grants ``SELECT`` to the runtime role ``sigot_app`` and
revokes ``INSERT``/``UPDATE``/``DELETE``, so they are read-only at the database
level in addition to the read-only API. RLS is intentionally not applied.

Primary keys are the natural INE / SPEI codes, which avoids sequences and makes
the seed data idempotent.
"""

from django.db import models


class Banco(models.Model):
    """SPEI bank: three-digit ``clave`` plus commercial name."""

    clave = models.CharField("clave SPEI", max_length=3, primary_key=True)
    nombre = models.CharField(max_length=150)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["clave"]
        verbose_name = "banco"
        verbose_name_plural = "bancos"

    def __str__(self) -> str:
        return f"{self.clave} {self.nombre}"


class GeoEstado(models.Model):
    """INE state, keyed by its two-digit CVEGEO (``31`` for Yucatán)."""

    cvegeo = models.CharField("CVEGEO", max_length=2, primary_key=True)
    nombre = models.CharField(max_length=100)

    class Meta:
        ordering = ["cvegeo"]
        verbose_name = "estado"
        verbose_name_plural = "estados"

    def __str__(self) -> str:
        return self.nombre


class GeoMunicipio(models.Model):
    """INE municipality, keyed by its five-digit CVEGEO (state + municipality)."""

    cvegeo = models.CharField("CVEGEO", max_length=5, primary_key=True)
    estado = models.ForeignKey(GeoEstado, on_delete=models.PROTECT, related_name="municipios")
    nombre = models.CharField(max_length=150)

    class Meta:
        ordering = ["cvegeo"]
        verbose_name = "municipio"
        verbose_name_plural = "municipios"

    def __str__(self) -> str:
        return self.nombre


class GeoLocalidad(models.Model):
    """INE locality, keyed by its nine-digit CVEGEO (state + municipality + locality)."""

    cvegeo = models.CharField("CVEGEO", max_length=9, primary_key=True)
    municipio = models.ForeignKey(
        GeoMunicipio, on_delete=models.PROTECT, related_name="localidades"
    )
    nombre = models.CharField(max_length=200)

    class Meta:
        ordering = ["cvegeo"]
        verbose_name = "localidad"
        verbose_name_plural = "localidades"

    def __str__(self) -> str:
        return self.nombre
