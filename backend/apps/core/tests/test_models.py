"""Model and RLS tests for the core tenancy layer."""

import uuid

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models import ProtectedError

from apps.core.models import Organization, User

pytestmark = pytest.mark.django_db


def set_org_context(org_id: uuid.UUID | str) -> None:
    """Set the tenant context for the current transaction (RLS)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def create_org(slug: str, config: dict | None = None) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config=config or {})
    set_org_context(org.id)
    org.save()
    return org


def create_user(org: Organization, email: str = "user@example.com") -> User:
    set_org_context(org.id)
    return User.objects.create_user(
        email=email, password="secret", organization=org, role=User.Role.ADMIN
    )


def test_valid_config_passes_clean() -> None:
    org = Organization(
        nombre="Org A",
        slug="org-a",
        config={"regla_cuadre": "bloqueo", "estado_parcial": True},
    )
    org.full_clean()


def test_unknown_config_key_is_rejected() -> None:
    org = Organization(nombre="Org A", slug="org-a", config={"desconocida": 1})
    with pytest.raises(ValidationError):
        org.full_clean()


def test_invalid_regla_cuadre_is_rejected() -> None:
    org = Organization(nombre="Org A", slug="org-a", config={"regla_cuadre": "otra"})
    with pytest.raises(ValidationError):
        org.full_clean()


def test_estado_parcial_must_be_boolean() -> None:
    org = Organization(nombre="Org A", slug="org-a", config={"estado_parcial": "sí"})
    with pytest.raises(ValidationError):
        org.full_clean()


def test_organization_delete_is_protected_by_users() -> None:
    org = create_org("org-a")
    create_user(org)

    with pytest.raises(ProtectedError):
        org.delete()


def test_rls_policies_cover_core_tables() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT tablename
            FROM pg_policies
            WHERE schemaname = current_schema()
              AND policyname = 'org_isolation'
              AND tablename IN ('core_organization', 'core_user')
            """
        )
        tables = {row[0] for row in cursor.fetchall()}

    assert tables == {"core_organization", "core_user"}
