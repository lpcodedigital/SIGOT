"""Base DRF views for the core domain."""

from django.db import connection
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView

from apps.core.managers import clear_current_org, set_current_org


def set_org_context(org_id) -> None:
    """Issue ``SET LOCAL app.current_org_id`` for the current transaction."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_org_id', %s, true)",
            [str(org_id)],
        )


class TenantAPIView(APIView):
    """Scope every authenticated request to its user's organization.

    ``initial`` runs right after DRF authenticates and, under
    ``ATOMIC_REQUESTS``, inside the request transaction. It issues ``SET LOCAL
    app.current_org_id`` so row-level security applies for the rest of the
    request, and records the tenant in the thread-local used by
    ``OrganizationManager``. Business views that cannot resolve a tenant fail
    closed with 403; shared catalogs set ``requires_tenant = False``.
    """

    requires_tenant = True

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        user = request.user
        org_id = getattr(user, "organization_id", None) if user.is_authenticated else None
        if org_id is not None:
            set_org_context(org_id)
            set_current_org(org_id)
        elif self.requires_tenant:
            raise PermissionDenied("Se requiere un contexto de organización.")

    def dispatch(self, request, *args, **kwargs):
        clear_current_org()
        try:
            return super().dispatch(request, *args, **kwargs)
        finally:
            clear_current_org()
