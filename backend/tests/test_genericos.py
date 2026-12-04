"""CA-04 tests: generic contact modules attached to a polymorphic owner.

Feature 03 TASK-04. Covers the three models (``Telefono``, ``Correo``,
``RedSocial``) bound to a test owner, the single-``principal`` rule at both the
serializer and the database (partial unique constraint) level, rejection of an
owner from another organization, and the standard RLS isolation for the three
new tables.
"""

import os
import uuid

import psycopg
import pytest
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, connection, transaction
from rest_framework.test import APIClient

from apps.core.models import Organization, User
from apps.genericos.models import Correo, RedSocial, Telefono

pytestmark = pytest.mark.django_db(transaction=True)

OWNER = "core.user"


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


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _owner(user: User) -> dict:
    return {"content_type": OWNER, "object_id": str(user.id)}


def _telefono(client: APIClient, owner: dict, **extra):
    payload = {**_owner_payload(owner), "numero": "9991234567", **extra}
    return client.post("/api/v1/genericos/telefonos/", payload, format="json")


def _owner_payload(owner: dict) -> dict:
    return {"content_type": owner["content_type"], "object_id": owner["object_id"]}


def _correo(client: APIClient, owner: dict, **extra):
    payload = {**_owner_payload(owner), "usuario": "contacto", **extra}
    return client.post("/api/v1/genericos/correos/", payload, format="json")


def _red(client: APIClient, owner: dict, **extra):
    payload = {
        **_owner_payload(owner),
        "tipo": RedSocial.Tipo.FACEBOOK,
        "url_o_usuario": "https://facebook.com/ejemplo",
        **extra,
    }
    return client.post("/api/v1/genericos/redes-sociales/", payload, format="json")


def test_create_three_contact_types_linked_to_owner() -> None:
    org = _make_org("a")
    owner = _make_user(org, "owner@example.com")
    client = _client(owner)
    owner_payload = _owner(owner)

    telefono = _telefono(client, owner_payload, whatsapp=True)
    correo = _correo(client, owner_payload, dominio=Correo.Dominio.OTRO, dominio_otro="empresa.mx")
    red = _red(client, owner_payload, tipo=RedSocial.Tipo.SITIO_WEB, url_o_usuario="sigot.mx")

    assert telefono.status_code == 201, telefono.json()
    assert correo.status_code == 201, correo.json()
    assert red.status_code == 201, red.json()

    assert telefono.json()["content_type"] == OWNER
    assert telefono.json()["object_id"] == str(owner.id)
    assert telefono.json()["whatsapp"] is True

    with transaction.atomic():
        _set_org(org.id)
        assert Telefono.objects.filter(organization=org, object_id=str(owner.id)).count() == 1
        assert Correo.objects.get().dominio_otro == "empresa.mx"
        assert RedSocial.objects.get().tipo == RedSocial.Tipo.SITIO_WEB


def test_single_principal_per_owner() -> None:
    org = _make_org("a")
    owner = _make_user(org, "owner@example.com")
    client = _client(owner)
    owner_payload = _owner(owner)

    first = _telefono(client, owner_payload, principal=True)
    second = _telefono(client, owner_payload, principal=True)
    other = _telefono(client, owner_payload, principal=False)

    assert first.status_code == 201, first.json()
    assert second.status_code == 400
    assert "principal" in second.json()
    assert other.status_code == 201, other.json()

    content_type = ContentType.objects.get_by_natural_key("core", "user")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            _set_org(org.id)
            Telefono.objects.create(
                organization=org,
                content_type=content_type,
                object_id=str(owner.id),
                numero="9990000000",
                principal=True,
            )


def test_rejects_owner_from_another_organization() -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")
    user_a = _make_user(org_a, "a@example.com")
    foreign_owner = _make_user(org_b, "b@example.com")

    response = _telefono(_client(user_a), _owner(foreign_owner))

    assert response.status_code == 400
    assert "object_id" in response.json()


def test_rls_isolates_generic_contacts() -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")
    user_a = _make_user(org_a, "a@example.com")
    user_b = _make_user(org_b, "b@example.com")
    content_type = ContentType.objects.get_by_natural_key("core", "user")

    for org, owner in ((org_a, user_a), (org_b, user_b)):
        with transaction.atomic():
            _set_org(org.id)
            Telefono.objects.create(
                organization=org,
                content_type=content_type,
                object_id=str(owner.id),
                numero="9991111111",
            )

    settings_dict = connection.settings_dict
    with psycopg.connect(
        dbname=settings_dict["NAME"],
        user="sigot_app",
        password=os.environ["SIGOT_APP_DB_PASSWORD"],
        host=settings_dict["HOST"] or None,
        port=settings_dict["PORT"] or None,
        autocommit=True,
    ) as conn:

        def count(org_id) -> int:
            with conn.cursor() as cursor:
                cursor.execute("SELECT set_config('app.current_org_id', %s, false)", [str(org_id)])
                cursor.execute("SELECT count(*) FROM genericos_telefono")
                return cursor.fetchone()[0]

        assert count(org_a.id) == 1
        assert count(org_b.id) == 1
        with conn.cursor() as cursor:
            cursor.execute("SELECT set_config('app.current_org_id', '', false)")
            cursor.execute("SELECT count(*) FROM genericos_telefono")
            assert cursor.fetchone()[0] == 0
