"""API tests for the media directory (feature 04 TASK-02).

Covers CA-01 (per-organization folio), CA-02 (posture history) and CA-03 (CLABE
validation, masked accounts and audited reveal).
"""

import json
import uuid

import pytest
from cryptography.fernet import Fernet
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.catalogos.models import Banco, GeoEstado, GeoMunicipio
from apps.core.fields import ENCRYPTED_PREFIX, mask_value
from apps.core.models import AuditLog, Organization, User
from apps.prensa.models import Medio, TipoMedio

pytestmark = pytest.mark.django_db(transaction=True)

VALID_CLABE = "002010077777777771"
INVALID_CLABE = "012345678901234567"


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


def _make_tipo(org: Organization, nombre: str = "Periódico") -> TipoMedio:
    with transaction.atomic():
        _set_org(org.id)
        return TipoMedio.objects.create(organization=org, nombre=nombre)


def _catalogos() -> GeoMunicipio:
    estado, _ = GeoEstado.objects.get_or_create(cvegeo="31", defaults={"nombre": "Yucatán"})
    municipio, _ = GeoMunicipio.objects.get_or_create(
        cvegeo="31050", defaults={"estado": estado, "nombre": "Mérida"}
    )
    Banco.objects.get_or_create(clave="002", defaults={"nombre": "Banamex"})
    return municipio


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _medio_payload(tipo: TipoMedio, user: User, **extra) -> dict:
    return {
        "nombre": "Diario de Yucatán",
        "tipo_medio": str(tipo.id),
        "responsable": str(user.id),
        "municipio": "31050",
        **extra,
    }


def _crear_medio(client: APIClient, tipo: TipoMedio, user: User, **extra) -> dict:
    response = client.post(
        "/api/v1/prensa/medios/", _medio_payload(tipo, user, **extra), format="json"
    )
    assert response.status_code == 201, response.json()
    return response.json()


def test_ca01_folio_is_sequential_per_organization() -> None:
    _catalogos()

    org_a = _make_org("a")
    user_a = _make_user(org_a, "a@example.com")
    tipo_a = _make_tipo(org_a)
    client_a = _client(user_a)

    first = _crear_medio(client_a, tipo_a, user_a)
    second = _crear_medio(client_a, tipo_a, user_a, nombre="Segundo medio")

    assert first["folio"] == "MED-0001"
    assert second["folio"] == "MED-0002"

    org_b = _make_org("b")
    user_b = _make_user(org_b, "b@example.com")
    tipo_b = _make_tipo(org_b)
    third = _crear_medio(_client(user_b), tipo_b, user_b)

    assert third["folio"] == "MED-0001"


def test_ca02_posture_change_appends_history() -> None:
    _catalogos()
    org = _make_org("hist")
    user = _make_user(org, "hist@example.com")
    tipo = _make_tipo(org)
    client = _client(user)
    medio = _crear_medio(client, tipo, user)

    assert medio["postura"] == Medio.Postura.NEUTRAL
    url = f"/api/v1/prensa/medios/{medio['id']}/postura/"

    changed = client.post(url, {"postura": "a_favor", "nota": "Línea editorial"}, format="json")
    assert changed.status_code == 200, changed.json()
    assert changed.json()["postura"] == Medio.Postura.A_FAVOR

    history = client.get(f"/api/v1/prensa/medios/{medio['id']}/historial-postura/")
    assert history.status_code == 200
    body = history.json()
    assert body["count"] == 1
    entry = body["results"][0]
    assert entry["anterior"] == Medio.Postura.NEUTRAL
    assert entry["nueva"] == Medio.Postura.A_FAVOR
    assert entry["nota"] == "Línea editorial"
    assert entry["usuario_email"] == user.email

    again = client.post(url, {"postura": "en_contra", "nota": "Revisión"}, format="json")
    assert again.status_code == 200, again.json()

    body = client.get(f"/api/v1/prensa/medios/{medio['id']}/historial-postura/").json()
    assert body["count"] == 2
    latest, original = body["results"]
    assert latest["anterior"] == Medio.Postura.A_FAVOR
    assert latest["nueva"] == Medio.Postura.EN_CONTRA
    assert original["anterior"] == Medio.Postura.NEUTRAL
    assert original["nueva"] == Medio.Postura.A_FAVOR


def test_ca02_rejects_repeated_posture() -> None:
    _catalogos()
    org = _make_org("same")
    user = _make_user(org, "same@example.com")
    tipo = _make_tipo(org)
    client = _client(user)
    medio = _crear_medio(client, tipo, user)

    response = client.post(
        f"/api/v1/prensa/medios/{medio['id']}/postura/",
        {"postura": Medio.Postura.NEUTRAL},
        format="json",
    )
    assert response.status_code == 400
    assert "postura" in response.json()


def test_ca03_clabe_validation_masking_and_audited_reveal() -> None:
    _catalogos()
    org = _make_org("bank")
    user = _make_user(org, "bank@example.com")
    tipo = _make_tipo(org)
    client = _client(user)
    medio = _crear_medio(client, tipo, user)
    cuentas_url = f"/api/v1/prensa/medios/{medio['id']}/cuentas/"

    rejected = client.post(
        cuentas_url,
        {"banco": "002", "titular": "Ana Pérez", "clabe": INVALID_CLABE},
        format="json",
    )
    assert rejected.status_code == 400
    assert "clabe" in rejected.json()

    created = client.post(
        cuentas_url,
        {"banco": "002", "titular": "Ana Pérez", "clabe": VALID_CLABE},
        format="json",
    )
    assert created.status_code == 201, created.json()
    cuenta = created.json()
    cuenta_id = cuenta["id"]

    assert cuenta["clabe_last4"] == "7771"
    assert cuenta["clabe_enmascarada"] == mask_value(VALID_CLABE)
    assert "clabe" not in cuenta
    assert VALID_CLABE not in json.dumps(cuenta)

    with transaction.atomic():
        _set_org(org.id)
        with connection.cursor() as cursor:
            cursor.execute("SELECT clabe FROM prensa_cuentabancaria WHERE id = %s", [cuenta_id])
            stored = cursor.fetchone()[0]
    assert stored.startswith(ENCRYPTED_PREFIX)

    listing = client.get(cuentas_url)
    assert listing.status_code == 200
    assert VALID_CLABE not in json.dumps(listing.json())

    revealed = client.post(
        "/api/v1/reveal",
        {"entidad": "prensa.CuentaBancaria", "id": cuenta_id, "campo": "clabe"},
        format="json",
    )
    assert revealed.status_code == 200, revealed.json()
    assert revealed.json()["valor"] == VALID_CLABE

    with transaction.atomic():
        _set_org(org.id)
        audit = AuditLog.objects.get(
            accion="revelar", entidad="prensa.CuentaBancaria", entity_id=str(cuenta_id)
        )
    assert audit.payload == {"campo": "clabe"}
