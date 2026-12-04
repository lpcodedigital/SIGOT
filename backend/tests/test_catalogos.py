"""CA-03 tests: shared catalogs are readable without tenant context and read-only.

Feature 03 TASK-03. Covers the seed command (banks + Yucatán geography), the
read-only endpoints, the absence of RLS on shared catalogs, and the database
privileges: the runtime role ``sigot_app`` holds ``SELECT`` only and cannot
mutate catalog tables.
"""

import os
import uuid

import psycopg
import pytest
from django.core.management import call_command
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.catalogos.management.commands.seed_catalogos import DATA_DIR
from apps.catalogos.models import Banco, GeoEstado, GeoLocalidad, GeoMunicipio
from apps.core.models import Organization, User

pytestmark = pytest.mark.django_db(transaction=True)

PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "DELETE")
CATALOG_TABLES = (
    "catalogos_banco",
    "catalogos_geoestado",
    "catalogos_geomunicipio",
    "catalogos_geolocalidad",
)


def _csv_rows(filename: str) -> int:
    with (DATA_DIR / filename).open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip()) - 1


def _set_org(value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [value])


def _make_org(slug: str = "org-a") -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(str(org.id))
        org.save()
    return org


def _make_user(org: Organization, email: str = "admin@example.com") -> User:
    with transaction.atomic():
        _set_org(str(org.id))
        return User.objects.create_user(
            email=email, password="secret", organization=org, role=User.Role.ADMIN
        )


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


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


def test_seed_loads_banks_and_yucatan_geography() -> None:
    call_command("seed_catalogos", verbosity=0)

    assert Banco.objects.count() == _csv_rows("bancos.csv")
    assert Banco.objects.filter(clave="002").exists()
    assert GeoEstado.objects.filter(cvegeo="31", nombre="Yucatán").exists()
    assert GeoMunicipio.objects.count() == _csv_rows("geo_municipios.csv")
    assert GeoMunicipio.objects.filter(cvegeo="31050", nombre="Mérida").exists()
    assert GeoLocalidad.objects.count() == GeoMunicipio.objects.count()
    assert GeoLocalidad.objects.filter(cvegeo="310500001", nombre="Mérida").exists()


def test_seed_is_idempotent() -> None:
    call_command("seed_catalogos", verbosity=0)
    counts = (
        Banco.objects.count(),
        GeoEstado.objects.count(),
        GeoMunicipio.objects.count(),
        GeoLocalidad.objects.count(),
    )

    call_command("seed_catalogos", verbosity=0)

    assert (
        Banco.objects.count(),
        GeoEstado.objects.count(),
        GeoMunicipio.objects.count(),
        GeoLocalidad.objects.count(),
    ) == counts


def test_banks_endpoint_lists_without_tenant_context() -> None:
    call_command("seed_catalogos", verbosity=0)
    org = _make_org()
    user = _make_user(org)
    _set_org("")

    response = _client(user).get("/api/v1/catalogos/bancos/")

    assert response.status_code == 200
    claves = {row["clave"] for row in response.json()}
    assert {"002", "006", "009"} <= claves


def test_geo_endpoints_and_filters() -> None:
    call_command("seed_catalogos", verbosity=0)
    org = _make_org()
    user = _make_user(org)
    client = _client(user)

    estados = client.get("/api/v1/catalogos/estados/")
    assert estados.status_code == 200
    assert any(row["cvegeo"] == "31" for row in estados.json())

    municipios = client.get("/api/v1/catalogos/municipios/?estado=31")
    assert municipios.status_code == 200
    assert len(municipios.json()) == _csv_rows("geo_municipios.csv")

    localidades = client.get("/api/v1/catalogos/localidades/?municipio=31050")
    assert localidades.status_code == 200
    assert [row["cvegeo"] for row in localidades.json()] == ["310500001"]


def test_catalog_endpoints_are_read_only() -> None:
    call_command("seed_catalogos", verbosity=0)
    org = _make_org()
    user = _make_user(org)
    client = _client(user)

    created = client.post("/api/v1/catalogos/bancos/", {"clave": "999"}, format="json")
    updated = client.put("/api/v1/catalogos/bancos/002/", {"nombre": "x"}, format="json")
    deleted = client.delete("/api/v1/catalogos/bancos/002/")

    assert created.status_code == 405
    assert updated.status_code == 405
    assert deleted.status_code == 405


def test_shared_catalog_is_visible_without_tenant_context_and_read_only_for_app() -> None:
    expected_banks = _csv_rows("bancos.csv")
    call_command("seed_catalogos", verbosity=0)

    with _app_connection() as conn:
        # No app.current_org_id is set: shared catalogs have no RLS, so rows are
        # still visible (contrast with tenant tables, which fail closed).
        with conn.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM catalogos_banco")
            assert cursor.fetchone()[0] == expected_banks

        # The runtime role can read but never write the catalogs.
        for table in CATALOG_TABLES:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT "
                    + ", ".join(
                        f"has_table_privilege('sigot_app', %s, '{privilege}')"
                        for privilege in PRIVILEGES
                    ),
                    [table] * len(PRIVILEGES),
                )
                granted = dict(zip(PRIVILEGES, cursor.fetchone(), strict=True))
            assert granted == {
                "SELECT": True,
                "INSERT": False,
                "UPDATE": False,
                "DELETE": False,
            }

        with conn.cursor() as cursor, pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute(
                "INSERT INTO catalogos_banco (clave, nombre, activo) VALUES ('999', 'Test', true)"
            )
