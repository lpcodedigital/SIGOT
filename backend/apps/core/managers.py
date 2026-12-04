"""Tenant-scoped managers and the request-local organization context.

The active organization lives in a thread-local that ``TenantAPIView`` sets once
the request is authenticated. Managers use it as defense in depth: whenever a
tenant is active the queryset is narrowed to it. When no tenant is active the
manager applies no extra filter and PostgreSQL row-level security remains the
final guarantee (it fails closed: without context the policy yields zero rows).
"""

import threading

from django.db import connection, models

_state = threading.local()


def set_org_context(org_id) -> None:
    """Issue ``SET LOCAL app.current_org_id`` for the current transaction."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_org_id', %s, true)",
            [str(org_id)],
        )


def set_current_org(org_id) -> None:
    """Record ``org_id`` as the active tenant for the current thread."""
    _state.org_id = str(org_id) if org_id is not None else None


def get_current_org() -> str | None:
    """Return the active tenant id for the current thread, if any."""
    return getattr(_state, "org_id", None)


def clear_current_org() -> None:
    """Drop the active tenant from the current thread."""
    _state.org_id = None


class OrganizationManager(models.Manager):
    """Default manager that scopes reads to the active tenant.

    This is the manager Django's admin relies on (``Model._default_manager``),
    keeping the ORM and the admin clean as defense in depth. For models with an
    ``organization`` foreign key it filters by ``organization_id``; for the
    ``Organization`` model itself it filters by the tenant's own primary key.
    """

    def get_queryset(self):
        queryset = super().get_queryset()
        org_id = get_current_org()
        if org_id is None:
            return queryset

        field_names = {field.name for field in self.model._meta.fields}
        if "organization" in field_names:
            return queryset.filter(organization_id=org_id)
        if self.model._meta.model_name == "organization":
            return queryset.filter(pk=org_id)
        return queryset
