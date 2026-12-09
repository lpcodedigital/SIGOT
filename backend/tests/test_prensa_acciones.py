"""Action tests for the media directory (feature 04 TASK-03).

Covers CA-04 (archive individual/multiple, hidden + reversible, blocked by open
obligations), CA-05 (definitive deletion: archived + folio confirmation + Admin
only, cascades to contacts/accounts, audited) and CA-06 (bulk reassignment of
the responsible user in one transaction).
"""

import uuid

import pytest
from cryptography.fernet import Fernet
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.catalogos.models import Banco, GeoEstado, GeoMunicipio
from apps.core.models import AuditLog, Organization, User
from apps.prensa import services
from apps.prensa.models import Contacto, CuentaBancaria, Medio, TipoMedio

pytestmark = pytest.mark.django_db(transaction=True)

VALID_CLABE = "002010077777777771"
BASE = "/api/v1/prensa/medios/"


@pytest.fixture(autouse=True)
def fernet_keys(settings):
    settings.FERNET_KEYS = [Fernet.generate_key().decode("ascii")]


def _set_org(org_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def _make_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(org.id)
        org.save()
    return org


def _make_user(org: Organization, email: str, role: str = User.Role.ADMIN) -> User:
    with transaction.atomic():
        _set_org(org.id)
        return User.objects.create_user(email=email, password="secret", organization=org, role=role)


def _catalogos() -> tuple[GeoMunicipio, Banco]:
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


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _medio_payload(tipo: TipoMedio, responsable: User, **extra) -> dict:
    return {
        "nombre": "Diario de Yucatán",
        "tipo_medio": str(tipo.id),
        "responsable": str(responsable.id),
        "municipio": "31050",
        **extra,
    }


def _crear_medio(client: APIClient, tipo: TipoMedio, responsable: User, **extra) -> dict:
    response = client.post(BASE, _medio_payload(tipo, responsable, **extra), format="json")
    assert response.status_code == 201, response.json()
    return response.json()


def _setup(email: str = "admin@example.com", role: str = User.Role.ADMIN):
    municipio, banco = _catalogos()
    org = _make_org(f"org-{uuid.uuid4().hex[:8]}")
    user = _make_user(org, email, role)
    tipo = _make_tipo(org)
    return org, user, tipo, municipio, banco


def test_ca04_archive_individual_hides_and_is_reversible() -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)
    medio = _crear_medio(client, tipo, admin)

    assert client.get(BASE).json()["count"] == 1

    archived = client.post(f"{BASE}{medio['id']}/archivar/")
    assert archived.status_code == 200, archived.json()
    assert archived.json()["archivado"] is True

    assert client.get(BASE).json()["count"] == 0
    assert client.get(f"{BASE}?archivado=true").json()["count"] == 1

    restored = client.post(f"{BASE}{medio['id']}/desarchivar/")
    assert restored.status_code == 200, restored.json()
    assert restored.json()["archivado"] is False
    assert client.get(BASE).json()["count"] == 1


def test_ca04_archive_multiple_and_rejects_more_than_twenty() -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)
    ids = [_crear_medio(client, tipo, admin, nombre=f"Medio {i}")["id"] for i in range(3)]

    response = client.post(f"{BASE}archivar-multiple/", {"ids": ids}, format="json")
    assert response.status_code == 200, response.json()
    assert response.json()["archivados"] == 3
    assert client.get(BASE).json()["count"] == 0
    assert client.get(f"{BASE}?archivado=true").json()["count"] == 3

    too_many = [str(uuid.uuid4()) for _ in range(21)]
    rejected = client.post(f"{BASE}archivar-multiple/", {"ids": too_many}, format="json")
    assert rejected.status_code == 400
    assert "ids" in rejected.json()


def test_ca04_archive_blocked_by_open_obligations(monkeypatch) -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)
    medio = _crear_medio(client, tipo, admin)

    monkeypatch.setattr(services, "tiene_obligaciones_abiertas", lambda medio: True)

    blocked = client.post(f"{BASE}{medio['id']}/archivar/")
    assert blocked.status_code == 400
    assert "obligaciones" in str(blocked.json())

    blocked_bulk = client.post(f"{BASE}archivar-multiple/", {"ids": [medio["id"]]}, format="json")
    assert blocked_bulk.status_code == 400
    assert "obligaciones" in str(blocked_bulk.json())


def test_ca05_deletion_requires_archive_folio_and_admin() -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)
    medio = _crear_medio(client, tipo, admin)

    not_archived = client.delete(
        f"{BASE}{medio['id']}/", {"folio_confirmacion": medio["folio"]}, format="json"
    )
    assert not_archived.status_code == 400
    assert "archiva" in str(not_archived.json()).lower()

    client.post(f"{BASE}{medio['id']}/archivar/")

    wrong_folio = client.delete(
        f"{BASE}{medio['id']}/", {"folio_confirmacion": "MED-9999"}, format="json"
    )
    assert wrong_folio.status_code == 400
    assert "folio_confirmacion" in wrong_folio.json()

    editor = _make_user(org, "editor@example.com", role=User.Role.EDITOR)
    forbidden = _client(editor).delete(
        f"{BASE}{medio['id']}/", {"folio_confirmacion": medio["folio"]}, format="json"
    )
    assert forbidden.status_code == 403


def test_ca05_deletion_cascades_and_is_audited() -> None:
    org, admin, tipo, municipio, banco = _setup()
    client = _client(admin)
    medio = _crear_medio(client, tipo, admin)
    medio_id = medio["id"]

    with transaction.atomic():
        _set_org(org.id)
        Medio.objects.get(pk=medio_id)
        Contacto.objects.create(organization=org, medio_id=medio_id, nombre="Ana Pérez")
        CuentaBancaria.objects.create(
            organization=org, medio_id=medio_id, banco=banco, titular="Ana Pérez", clabe=VALID_CLABE
        )

    client.post(f"{BASE}{medio_id}/archivar/")
    response = client.delete(
        f"{BASE}{medio_id}/", {"folio_confirmacion": medio["folio"]}, format="json"
    )
    assert response.status_code == 204, response.content

    with transaction.atomic():
        _set_org(org.id)
        assert not Medio.objects.filter(pk=medio_id).exists()
        assert Contacto.objects.filter(medio_id=medio_id).count() == 0
        assert CuentaBancaria.objects.filter(medio_id=medio_id).count() == 0
        audit = AuditLog.objects.get(
            accion="eliminar", entidad="prensa.Medio", entity_id=str(medio_id)
        )
    assert audit.payload["folio"] == medio["folio"]


def test_ca05_deletion_blocked_by_open_obligations(monkeypatch) -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)
    medio = _crear_medio(client, tipo, admin)
    client.post(f"{BASE}{medio['id']}/archivar/")

    monkeypatch.setattr(services, "tiene_obligaciones_abiertas", lambda medio: True)

    blocked = client.delete(
        f"{BASE}{medio['id']}/", {"folio_confirmacion": medio["folio"]}, format="json"
    )
    assert blocked.status_code == 400
    assert "obligaciones" in str(blocked.json())


def test_ca06_bulk_reassignment_updates_all_media_for_admin_only() -> None:
    org, admin, tipo, _, _ = _setup()
    origen = _make_user(org, "origen@example.com", role=User.Role.EDITOR)
    destino = _make_user(org, "destino@example.com", role=User.Role.EDITOR)
    client = _client(admin)
    medio_ids = [_crear_medio(client, tipo, origen, nombre=f"Medio {i}")["id"] for i in range(3)]

    url = "/api/v1/prensa/reasignar-responsable"
    payload = {"usuario_origen": str(origen.id), "usuario_destino": str(destino.id)}

    forbidden = _client(origen).post(url, payload, format="json")
    assert forbidden.status_code == 403

    response = client.post(url, payload, format="json")
    assert response.status_code == 200, response.json()
    assert response.json()["actualizados"] == 3

    with transaction.atomic():
        _set_org(org.id)
        for medio_id in medio_ids:
            assert Medio.objects.get(pk=medio_id).responsable_id == destino.id


def test_ca06_reassignment_rejects_unknown_user() -> None:
    org, admin, tipo, _, _ = _setup()
    client = _client(admin)

    payload = {
        "usuario_origen": str(admin.id),
        "usuario_destino": str(uuid.uuid4()),
    }
    response = client.post("/api/v1/prensa/reasignar-responsable", payload, format="json")
    assert response.status_code == 400
    assert "usuario_destino" in response.json()
