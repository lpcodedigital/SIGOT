"""Internal API for writing the append-only audit log.

``log()`` is the single write path for :class:`~apps.core.models.AuditLog`.
Callers must operate inside the tenant context (``SET LOCAL
app.current_org_id``); row-level security enforces it, so writing without
context fails closed.

Each row extends a per-organization hash chain::

    hash = sha256(prev_hash + canonical_content)

The first row of an organization chains from :data:`GENESIS_HASH`. A lock on
the organization row serializes insertions for that tenant, keeping the chain
consistent under concurrency (including the insert of the very first row).
"""

import hashlib
import json

from django.db import transaction

from apps.core.models import AuditLog, Organization

GENESIS_HASH = "0" * 64


def _canonical_content(entry: AuditLog) -> str:
    """Deterministic serialization of the fields protected by the hash."""
    return json.dumps(
        {
            "organization_id": str(entry.organization_id),
            "user_id": str(entry.user_id) if entry.user_id else None,
            "accion": entry.accion,
            "entidad": entry.entidad,
            "entity_id": entry.entity_id,
            "payload": entry.payload,
            "ip": str(entry.ip) if entry.ip else None,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def compute_hash(prev_hash: str, entry: AuditLog) -> str:
    """Return the chained SHA-256 hex digest for ``entry``."""
    return hashlib.sha256((prev_hash + _canonical_content(entry)).encode("utf-8")).hexdigest()


def log(
    accion: str,
    entidad: str,
    *,
    organization,
    user=None,
    entity_id: str = "",
    payload: dict | None = None,
    ip: str | None = None,
) -> AuditLog:
    """Append one audit entry for ``organization`` and return it.

    Must be called with the tenant context already set on the connection.
    """
    org_id = organization.pk if isinstance(organization, Organization) else organization

    with transaction.atomic():
        # Per-organization mutex: serializes insertions so the chain cannot
        # fork, and also covers the empty-log case where there is no prior row
        # to lock. RLS makes this a no-op raise when the context is missing.
        Organization.objects.select_for_update().get(pk=org_id)

        # No row lock here: the Organization mutex above already serializes
        # insertions for this org, and the runtime role (sigot_app) has UPDATE
        # revoked on this append-only table, so FOR UPDATE would be denied.
        last = AuditLog.objects.filter(organization_id=org_id).order_by("-id").first()
        prev_hash = last.hash if last else GENESIS_HASH

        entry = AuditLog(
            organization_id=org_id,
            user=user,
            accion=accion,
            entidad=entidad,
            entity_id=entity_id or "",
            payload=payload if payload is not None else {},
            ip=ip,
            prev_hash=prev_hash,
        )
        entry.hash = compute_hash(prev_hash, entry)
        entry.save()
        return entry
