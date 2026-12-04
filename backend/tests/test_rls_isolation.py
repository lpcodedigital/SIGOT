"""CA-01 isolation test: RLS fails closed for the runtime role (TASK-05).

Runs with committed data (``transaction=True``) so a second connection opened as
``sigot_app`` — not the migration/owner role — sees exactly what was written.
The three controls of CA-01:

(a) positive: org A sees its own rows;
(b) negative: org B does not see org A's rows;
(c) cross-insert: context A, row claiming org B → ``WITH CHECK`` rejects it.
"""

import os
import uuid

import psycopg
import pytest
from django.db import connection, transaction

from apps.core.models import Organization, User

pytestmark = pytest.mark.django_db(transaction=True)


def set_org_context(org_id) -> None:
    """Set ``app.current_org_id`` for the current transaction (RLS context)."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def create_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        set_org_context(org.id)
        org.save()
    return org


def create_user(org: Organization, email: str) -> User:
    with transaction.atomic():
        set_org_context(org.id)
        return User.objects.create_user(
            email=email, password="secret", organization=org, role=User.Role.ADMIN
        )


def app_connection() -> psycopg.Connection:
    """Open a second connection as the runtime role ``sigot_app``."""
    settings_dict = connection.settings_dict
    return psycopg.connect(
        dbname=settings_dict["NAME"],
        user="sigot_app",
        password=os.environ["SIGOT_APP_DB_PASSWORD"],
        host=settings_dict["HOST"] or None,
        port=settings_dict["PORT"] or None,
        autocommit=True,
    )


def set_session_org(conn: psycopg.Connection, org_id) -> None:
    """Set the tenant for the whole session of the ``sigot_app`` connection."""
    with conn.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, false)", [str(org_id)])


def count_users(conn: psycopg.Connection, org_id) -> int:
    with conn.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM core_user WHERE organization_id = %s", [str(org_id)])
        return cursor.fetchone()[0]


def test_rls_isolation_three_controls() -> None:
    org_a = create_org("a")
    org_b = create_org("b")
    create_user(org_a, "a@example.com")
    create_user(org_b, "b@example.com")

    with app_connection() as conn:
        # (a) Positive control: org A sees its own row and not org B's.
        set_session_org(conn, org_a.id)
        assert count_users(conn, org_a.id) == 1
        assert count_users(conn, org_b.id) == 0

        # (b) Negative control: org B cannot see org A's rows.
        set_session_org(conn, org_b.id)
        assert count_users(conn, org_a.id) == 0
        assert count_users(conn, org_b.id) == 1

        # No context at all → fails closed (zero rows).
        with conn.cursor() as cursor:
            cursor.execute("SELECT set_config('app.current_org_id', '', false)")
        assert count_users(conn, org_a.id) == 0
        assert count_users(conn, org_b.id) == 0

        # (c) Cross insert: context A, row claiming org B → WITH CHECK rejects.
        set_session_org(conn, org_a.id)
        with conn.cursor() as cursor, pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute(
                """
                INSERT INTO core_user
                    (id, password, is_superuser, email, role,
                     is_active, is_staff, organization_id)
                VALUES (%s, %s, false, %s, 'admin', true, false, %s)
                """,
                [str(uuid.uuid4()), "x", "cross@example.com", str(org_b.id)],
            )


def test_rls_hides_foreign_organizations_row() -> None:
    org_a = create_org("a")
    create_org("b")

    with app_connection() as conn:
        set_session_org(conn, org_a.id)
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM core_organization")
            visible = {str(row[0]) for row in cursor.fetchall()}

    assert visible == {str(org_a.id)}
