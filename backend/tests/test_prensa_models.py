"""Model tests for the media directory (feature 04 TASK-01).

Covers the three model guarantees of TASK-01:

* the folio is unique per organization and two organizations keep independent
  sequences (CA-01);
* ``HistorialPostura`` is append-only for the runtime role (CA-02 foundation).

Requests are exercised through the ORM under the migration role; the append-only
check opens a second connection as ``sigot_app``, mirroring the audit-log test.
"""

import os
import uuid

import psycopg
import pytest
from django.db import IntegrityError, connection, transaction

from apps.catalogos.models import Banco, GeoEstado, GeoMunicipio
from apps.core.models import Organization, User
from apps.prensa.models import FolioSeq, HistorialPostura, Medio, TipoMedio

pytestmark = pytest.mark.django_db


def _set_org(org_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def _make_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(org.id)
        org.save()
    return org


def _make_user(org: Organization, email: str) -> User:
    with transaction.atomic():
        _set_org(org.id)
        return User.objects.create_user(
            email=email, password="secret", organization=org, role=User.Role.ADMIN
        )


def _catalogs() -> tuple[GeoMunicipio, Banco]:
    estado, _ = GeoEstado.objects.get_or_create(cvegeo="31", defaults={"nombre": "Yucatán"})
    municipio, _ = GeoMunicipio.objects.get_or_create(
        cvegeo="31050", defaults={"estado": estado, "nombre": "Mérida"}
    )
    banco, _ = Banco.objects.get_or_create(clave="002", defaults={"nombre": "Banamex"})
    return municipio, banco


def _make_tipo(org: Organization) -> TipoMedio:
    with transaction.atomic():
        _set_org(org.id)
        return TipoMedio.objects.create(organization=org, nombre="Periódico")


def _make_medio(
    org: Organization,
    folio: str,
    tipo: TipoMedio,
    responsable: User,
    municipio: GeoMunicipio,
    *,
    nombre: str = "Medio",
) -> Medio:
    with transaction.atomic():
        _set_org(org.id)
        return Medio.objects.create(
            organization=org,
            folio=folio,
            nombre=nombre,
            tipo_medio=tipo,
            responsable=responsable,
            municipio=municipio,
        )


def _next_folio(org: Organization) -> str:
    with transaction.atomic():
        _set_org(org.id)
        return FolioSeq.siguiente_folio(org)


def _app_connection() -> psycopg.Connection:
    settings_dict = connection.settings_dict
    return psycopg.connect(
        dbname=settings_dict["NAME"],
        user="sigot_app",
        password=os.environ["SIGOT_APP_DB_PASSWORD"],
        host=settings_dict["HOST"] or None,
        port=settings_dict["PORT"] or None,
        autocommit=True,
    )


def test_folio_is_unique_per_organization_and_reusable_across_orgs() -> None:
    municipio, _ = _catalogs()

    org_a = _make_org("a")
    tipo_a = _make_tipo(org_a)
    user_a = _make_user(org_a, "a@example.com")
    _make_medio(org_a, "MED-0001", tipo_a, user_a, municipio)

    with pytest.raises(IntegrityError):
        _make_medio(org_a, "MED-0001", tipo_a, user_a, municipio, nombre="Duplicado")

    org_b = _make_org("b")
    tipo_b = _make_tipo(org_b)
    user_b = _make_user(org_b, "b@example.com")
    _make_medio(org_b, "MED-0001", tipo_b, user_b, municipio)

    with transaction.atomic():
        _set_org(org_a.id)
        assert Medio.objects.filter(organization=org_a, folio="MED-0001").count() == 1
    with transaction.atomic():
        _set_org(org_b.id)
        assert Medio.objects.filter(organization=org_b, folio="MED-0001").count() == 1


def test_folio_sequence_is_independent_per_organization() -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")

    assert _next_folio(org_a) == "MED-0001"
    assert _next_folio(org_a) == "MED-0002"
    assert _next_folio(org_b) == "MED-0001"
    assert _next_folio(org_a) == "MED-0003"


def test_historial_postura_is_append_only_for_runtime_role() -> None:
    with _app_connection() as conn, conn.cursor() as cursor:
        cursor.execute(
            "SELECT "
            "has_table_privilege('sigot_app', 'prensa_historialpostura', 'SELECT'), "
            "has_table_privilege('sigot_app', 'prensa_historialpostura', 'INSERT'), "
            "has_table_privilege('sigot_app', 'prensa_historialpostura', 'UPDATE'), "
            "has_table_privilege('sigot_app', 'prensa_historialpostura', 'DELETE')"
        )
        assert cursor.fetchone() == (True, True, False, False)

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute("UPDATE prensa_historialpostura SET nota = nota")

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute("DELETE FROM prensa_historialpostura")


def test_historial_postura_records_posture_changes() -> None:
    municipio, _ = _catalogs()
    org = _make_org("hist")
    tipo = _make_tipo(org)
    user = _make_user(org, "hist@example.com")
    medio = _make_medio(org, "MED-0001", tipo, user, municipio)

    with transaction.atomic():
        _set_org(org.id)
        HistorialPostura.objects.create(
            organization=org,
            medio=medio,
            anterior=Medio.Postura.NEUTRAL,
            nueva=Medio.Postura.A_FAVOR,
            nota="Cambio de línea editorial",
            usuario=user,
        )
        entries = list(HistorialPostura.objects.filter(medio=medio))
        medio.postura = Medio.Postura.A_FAVOR
        medio.save(update_fields=["postura"])

    assert len(entries) == 1
    assert entries[0].anterior == Medio.Postura.NEUTRAL
    assert entries[0].nueva == Medio.Postura.A_FAVOR
