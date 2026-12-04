"""Runtime-role privileges from the base-privileges migration (TASK-05).

Moved here from TASK-02 (see ``progress/history.md``): TASK-02 only owned
``migrations/`` and pytest did not yet discover ``backend/apps/*/tests/``.
This confirms both halves of ``0002_default_privileges``:

* the retroactive GRANTs on the tables that already existed in ``0001_initial``;
* the ``ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate`` applied to tables
  created afterwards (a probe table is created by ``sigot_migrate`` itself, the
  role the defaults are registered for).
"""

import os

import psycopg
import pytest
from django.db import connection

PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "DELETE")


def migrate_connection() -> psycopg.Connection:
    """Open a connection as the DDL role ``sigot_migrate`` (owner of defaults)."""
    settings_dict = connection.settings_dict
    return psycopg.connect(
        dbname=settings_dict["NAME"],
        user="sigot_migrate",
        password=os.environ["SIGOT_MIGRATE_DB_PASSWORD"],
        host=settings_dict["HOST"] or None,
        port=settings_dict["PORT"] or None,
        autocommit=True,
    )


def app_privileges(conn: psycopg.Connection, table: str) -> dict[str, bool]:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT "
            + ", ".join(
                f"has_table_privilege('sigot_app', %s, '{privilege}')" for privilege in PRIVILEGES
            ),
            [table] * len(PRIVILEGES),
        )
        values = cursor.fetchone()
    return dict(zip(PRIVILEGES, (bool(value) for value in values), strict=True))


def all_privileges() -> dict[str, bool]:
    return dict.fromkeys(PRIVILEGES, True)


@pytest.mark.django_db
def test_retroactive_grants_cover_0001_tables() -> None:
    with migrate_connection() as conn:
        assert app_privileges(conn, "core_organization") == all_privileges()
        assert app_privileges(conn, "core_user") == all_privileges()


@pytest.mark.django_db(transaction=True)
def test_default_privileges_apply_to_new_tables() -> None:
    table = "probe_default_privileges"
    with migrate_connection() as conn, conn.cursor() as cursor:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        cursor.execute(f"CREATE TABLE {table} (id integer)")
        try:
            assert app_privileges(conn, table) == all_privileges()
        finally:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")
