"""CA-01 tests: encrypted field, masking and audited reveal (feature 03 TASK-01).

A test-only model exercises the field end to end: the row is written as an
``enc:v1:`` ciphertext (checked with direct SQL), read back decrypted, masked
by default, and revealed through the endpoint with an ``audit_log`` entry.
"""

import uuid

import pytest
from cryptography.fernet import Fernet
from django.db import connection, models, transaction
from rest_framework.test import APIClient

from apps.core.fields import ENCRYPTED_PREFIX, EncryptedTextField, mask_value
from apps.core.models import AuditLog, Organization, User
from apps.core.reveal import AUDIT_ACCION_REVEAL

pytestmark = pytest.mark.django_db(transaction=True)

CLABE = "012345678901234567"


class ClabeDemo(models.Model):
    """Test-only tenant-scoped model with an encrypted field."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    clabe = EncryptedTextField()

    class Meta:
        app_label = "core"
        db_table = "test_encrypted_clabe"


@pytest.fixture(autouse=True)
def fernet_keys(settings):
    settings.FERNET_KEYS = [Fernet.generate_key().decode("ascii")]


@pytest.fixture
def clabe_table():
    with connection.schema_editor() as editor:
        editor.create_model(ClabeDemo)
    try:
        yield ClabeDemo
    finally:
        with connection.schema_editor() as editor:
            editor.delete_model(ClabeDemo)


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


def _create_clabe(org: Organization) -> ClabeDemo:
    with transaction.atomic():
        _set_org(org.id)
        return ClabeDemo.objects.create(organization=org, clabe=CLABE)


def _stored_value(pk) -> str:
    with connection.cursor() as cursor:
        cursor.execute("SELECT clabe FROM test_encrypted_clabe WHERE id = %s", [str(pk)])
        return cursor.fetchone()[0]


def test_field_stores_ciphertext_at_rest(clabe_table) -> None:
    org = _make_org("cipher")
    obj = _create_clabe(org)

    stored = _stored_value(obj.id)
    assert stored.startswith(ENCRYPTED_PREFIX)
    assert CLABE not in stored
    assert stored != CLABE

    with transaction.atomic():
        _set_org(org.id)
        reloaded = ClabeDemo.objects.get(pk=obj.id)
    assert reloaded.clabe == CLABE
    assert mask_value(reloaded.clabe) == f"{'*' * 14}{CLABE[-4:]}"


def test_reveal_returns_clear_value_and_writes_audit_log(clabe_table) -> None:
    org = _make_org("reveal")
    user = _make_user(org, "admin@example.com")
    obj = _create_clabe(org)

    client = APIClient()
    client.force_authenticate(user=user)
    response = client.post(
        "/api/v1/reveal",
        {"entidad": "core.ClabeDemo", "id": str(obj.id), "campo": "clabe"},
        format="json",
    )

    assert response.status_code == 200
    assert response.json() == {"valor": CLABE}

    with transaction.atomic():
        _set_org(org.id)
        entry = AuditLog.objects.get(accion=AUDIT_ACCION_REVEAL)
        assert entry.organization_id == org.id
    assert entry.user_id == user.id
    assert entry.entidad == "core.ClabeDemo"
    assert entry.entity_id == str(obj.id)
    assert entry.payload["campo"] == "clabe"
    assert entry.ip is not None


def test_reveal_is_denied_to_viewer(clabe_table) -> None:
    org = _make_org("viewer")
    viewer = _make_user(org, "visor@example.com", role=User.Role.VISOR)
    obj = _create_clabe(org)

    client = APIClient()
    client.force_authenticate(user=viewer)
    response = client.post(
        "/api/v1/reveal",
        {"entidad": "core.ClabeDemo", "id": str(obj.id), "campo": "clabe"},
        format="json",
    )

    assert response.status_code == 403
    with transaction.atomic():
        _set_org(org.id)
        assert not AuditLog.objects.filter(accion=AUDIT_ACCION_REVEAL).exists()


def test_reveal_rejects_non_encrypted_field(clabe_table) -> None:
    org = _make_org("plain")
    user = _make_user(org, "admin2@example.com")
    obj = _create_clabe(org)

    client = APIClient()
    client.force_authenticate(user=user)
    response = client.post(
        "/api/v1/reveal",
        {"entidad": "core.ClabeDemo", "id": str(obj.id), "campo": "id"},
        format="json",
    )

    assert response.status_code == 400


def test_reveal_is_scoped_to_the_callers_organization(clabe_table) -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")
    admin_a = _make_user(org_a, "a-admin@example.com")
    foreign = _create_clabe(org_b)

    client = APIClient()
    client.force_authenticate(user=admin_a)
    response = client.post(
        "/api/v1/reveal",
        {"entidad": "core.ClabeDemo", "id": str(foreign.id), "campo": "clabe"},
        format="json",
    )

    assert response.status_code == 404
    with transaction.atomic():
        _set_org(org_a.id)
        assert not AuditLog.objects.filter(accion=AUDIT_ACCION_REVEAL).exists()
