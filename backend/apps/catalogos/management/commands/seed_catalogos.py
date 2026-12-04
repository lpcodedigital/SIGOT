"""Load the shared catalogs: SPEI banks and Yucatán geography (CA-03).

The seed data lives in ``backend/apps/catalogos/data/`` (small CSV files, not the
original INE/SPEI spreadsheets). The command is idempotent: it upserts by the
natural code, so re-running it only refreshes names/attributes.

The catalog tables are read-only for the runtime role ``sigot_app`` (the
migration revokes INSERT/UPDATE/DELETE), so this maintenance command must run as
the DDL role, e.g.::

    DATABASE_URL="$DATABASE_URL_MIGRATE" python manage.py seed_catalogos

For Yucatán we seed every municipality (CVEGEO ``31xxx``) and the municipal
cabecera as its locality (locality code ``0001``). Additional INE localities can
be added later by extending the ``data/`` files.
"""

import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalogos.models import Banco, GeoEstado, GeoLocalidad, GeoMunicipio

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read_rows(filename: str) -> list[dict[str, str]]:
    with (DATA_DIR / filename).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "sí", "si", "yes"}


class Command(BaseCommand):
    help = (
        "Carga los catálogos compartidos (bancos SPEI y geo de Yucatán). "
        'Ejecutar con el rol de migración: DATABASE_URL="$DATABASE_URL_MIGRATE" '
        "python manage.py seed_catalogos (sigot_app solo tiene SELECT)."
    )

    def handle(self, *args, **options):
        with transaction.atomic():
            bancos = self._seed_bancos()
            estados = self._seed_estados()
            municipios = self._seed_municipios()
            localidades = self._seed_localidades()

        self.stdout.write(
            self.style.SUCCESS(
                "Catálogos cargados: "
                f"{bancos} bancos, {estados} estados, "
                f"{municipios} municipios, {localidades} localidades."
            )
        )

    def _seed_bancos(self) -> int:
        count = 0
        for row in _read_rows("bancos.csv"):
            Banco.objects.update_or_create(
                clave=row["clave"].strip(),
                defaults={
                    "nombre": row["nombre"].strip(),
                    "activo": _as_bool(row["activo"]),
                },
            )
            count += 1
        return count

    def _seed_estados(self) -> int:
        count = 0
        for row in _read_rows("geo_estados.csv"):
            GeoEstado.objects.update_or_create(
                cvegeo=row["cvegeo"].strip(),
                defaults={"nombre": row["nombre"].strip()},
            )
            count += 1
        return count

    def _seed_municipios(self) -> int:
        estados = {estado.cvegeo: estado for estado in GeoEstado.objects.all()}
        count = 0
        for row in _read_rows("geo_municipios.csv"):
            cvegeo = row["cvegeo"].strip()
            estado = estados.get(cvegeo[:2])
            if estado is None:
                raise ValueError(
                    f"El municipio {cvegeo} referencia un estado no sembrado ({cvegeo[:2]})."
                )
            GeoMunicipio.objects.update_or_create(
                cvegeo=cvegeo,
                defaults={"nombre": row["nombre"].strip(), "estado": estado},
            )
            count += 1
        return count

    def _seed_localidades(self) -> int:
        count = 0
        for municipio in GeoMunicipio.objects.all():
            cabecera = f"{municipio.cvegeo}0001"
            GeoLocalidad.objects.update_or_create(
                cvegeo=cabecera,
                defaults={"nombre": municipio.nombre, "municipio": municipio},
            )
            count += 1
        return count
