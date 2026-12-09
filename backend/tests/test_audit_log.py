"""Tests for the append-only, hash-chained audit log (TASK-03)."""

import hashlib
import json
import os
import threading
import uuid

import psycopg
import pytest
from django.db import connection, transaction

from apps.core import audit
from apps.core.models import AuditLog, Organization


def set_org_context(org_id, *, local: bool = True) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, %s)", [str(org_id), local])


def create_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        set_org_context(org.id)
        org.save()
    return org


def expected_hash(prev_hash: str, entry: AuditLog) -> str:
    """Recompute the documented hash independently of the implementation."""
    content = {
        "organization_id": str(entry.organization_id),
        "user_id": str(entry.user_id) if entry.user_id else None,
        "accion": entry.accion,
        "entidad": entry.entidad,
        "entity_id": entry.entity_id,
        "payload": entry.payload,
        "ip": str(entry.ip) if entry.ip else None,
    }
    serialized = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256((prev_hash + serialized).encode("utf-8")).hexdigest()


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


@pytest.mark.django_db
def test_hash_chain_is_integrity_preserving() -> None:
    org = create_org("chain")
    with transaction.atomic():
        set_org_context(org.id)
        first = audit.log("crear", "documento", organization=org, payload={"n": 1})
        second = audit.log("editar", "documento", organization=org, payload={"n": 2})
        third = audit.log("borrar", "documento", organization=org, payload={"n": 3})

    entries = [first, second, third]
    assert entries[0].prev_hash == audit.GENESIS_HASH
    assert entries[1].prev_hash == entries[0].hash
    assert entries[2].prev_hash == entries[1].hash

    for prev, entry in [(audit.GENESIS_HASH, first), (first.hash, second), (second.hash, third)]:
        assert len(entry.hash) == 64
        assert entry.hash != prev
        assert entry.hash == expected_hash(prev, entry)

    assert len({entry.hash for entry in entries}) == 3


@pytest.mark.django_db(transaction=True)
def test_runtime_role_can_append_via_the_log_sql_pattern() -> None:
    """audit.log() must work as ``sigot_app``: plain SELECT + INSERT only.

    Regression test for the 2026-12-04 hotfix: ``SELECT ... FOR UPDATE`` on
    ``core_audit_log`` is denied for the runtime role (UPDATE revoked,
    append-only), so the read path must stay lock-free.
    """
    org = create_org("runtime-role")
    with app_connection() as conn, conn.cursor() as cursor:
        # autocommit: the context must live at session level, not transaction.
        cursor.execute("SELECT set_config('app.current_org_id', %s, false)", [str(org.id)])

        # FOR UPDATE remains denied (documents why audit.log() must not lock).
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute(
                "SELECT id FROM core_audit_log WHERE organization_id = %s FOR UPDATE",
                [str(org.id)],
            )

        # The exact pattern audit.log() relies on: unlocked read + insert.
        cursor.execute(
            "SELECT hash FROM core_audit_log WHERE organization_id = %s ORDER BY id DESC LIMIT 1",
            [str(org.id)],
        )
        assert cursor.fetchone() is None
        cursor.execute(
            """
            INSERT INTO core_audit_log
                (accion, entidad, entity_id, payload, ip, created_at,
                 prev_hash, hash, organization_id, user_id)
            VALUES ('crear', 'documento', '', '{}', NULL, now(),
                    %s, %s, %s, NULL)
            """,
            [audit.GENESIS_HASH, "0" * 64, str(org.id)],
        )


@pytest.mark.django_db
def test_sigot_app_cannot_update_or_delete_audit_log() -> None:
    with app_connection() as conn, conn.cursor() as cursor:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute("UPDATE core_audit_log SET accion = accion")

        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cursor.execute("DELETE FROM core_audit_log")

        cursor.execute("SELECT count(*) FROM core_audit_log")
        assert cursor.fetchone() == (0,)


@pytest.mark.django_db(transaction=True)
def test_two_concurrent_inserts_keep_the_chain() -> None:
    org = create_org("concurrent")
    results: list[tuple[int, str, str]] = []
    errors: list[BaseException] = []

    def worker(n: int) -> None:
        try:
            with transaction.atomic():
                set_org_context(org.id)
                entry = audit.log("crear", "documento", organization=org, payload={"n": n})
                results.append((n, entry.prev_hash, entry.hash))
        except BaseException as exc:  # pragma: no cover - surfaced via assert
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(n,), daemon=True) for n in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=15)

    assert all(not thread.is_alive() for thread in threads), "concurrent insert deadlocked"
    assert not errors, errors
    assert len(results) == 2

    with transaction.atomic():
        set_org_context(org.id)
        entries = list(AuditLog.objects.order_by("id"))

    assert len(entries) == 2
    assert entries[0].prev_hash == audit.GENESIS_HASH
    assert entries[1].prev_hash == entries[0].hash
    assert entries[0].hash == expected_hash(audit.GENESIS_HASH, entries[0])
    assert entries[1].hash == expected_hash(entries[0].hash, entries[1])
    assert {entry.payload["n"] for entry in entries} == {0, 1}
