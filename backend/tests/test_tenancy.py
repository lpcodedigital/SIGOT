"""Tenant context and scoped-manager tests (TASK-04, falla cerrada)."""

import uuid

import pytest
from django.db import connection, transaction
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.core.managers import clear_current_org, set_current_org
from apps.core.models import Organization, User
from apps.core.views import TenantAPIView

pytestmark = pytest.mark.django_db

factory = APIRequestFactory()


@pytest.fixture(autouse=True)
def _clean_tenant_context():
    clear_current_org()
    yield
    clear_current_org()


def set_org_context(org_id, value: str | None = None) -> None:
    """Set (or clear, with ``value=""``) the tenant context on the connection."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_org_id', %s, true)",
            [str(org_id) if value is None else value],
        )


def create_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    set_org_context(org.id)
    with transaction.atomic():
        org.save()
    return org


def create_user(org: Organization, email: str) -> User:
    set_org_context(org.id)
    return User.objects.create_user(
        email=email, password="secret", organization=org, role=User.Role.ADMIN
    )


class _OrgProbeView(TenantAPIView):
    """Shared-catalog style probe: reports the visible organizations."""

    requires_tenant = False

    def get(self, request):
        orgs = list(Organization.objects.all())
        return Response({"count": len(orgs), "ids": [str(org.id) for org in orgs]})


class _BusinessView(TenantAPIView):
    def get(self, request):
        return Response({"ok": True})


def test_request_without_tenant_context_returns_zero_rows() -> None:
    org = create_org("a")
    # Simulate a connection with no tenant context: RLS must fail closed.
    set_org_context(org.id, value="")

    response = _OrgProbeView.as_view()(factory.get("/probe/"))

    assert response.status_code == 200
    assert response.data == {"count": 0, "ids": []}


def test_authenticated_request_only_sees_own_org() -> None:
    org_a = create_org("a")
    user_a = create_user(org_a, "a@example.com")
    create_org("b")
    set_org_context(org_a.id, value="")

    request = factory.get("/probe/")
    force_authenticate(request, user=user_a)
    response = _OrgProbeView.as_view()(request)

    assert response.status_code == 200
    assert response.data["ids"] == [str(org_a.id)]


def test_business_view_without_authentication_is_denied() -> None:
    response = _BusinessView.as_view()(factory.get("/business/"))

    assert response.status_code == 403


def test_manager_narrows_queryset_to_thread_local_org() -> None:
    org_a = create_org("a")
    create_user(org_a, "a@example.com")
    org_b = create_org("b")
    create_user(org_b, "b@example.com")

    # RLS would only expose org A; the manager must narrow to A on top of that.
    set_org_context(org_a.id)
    set_current_org(org_a.id)
    assert [org.id for org in Organization.objects.all()] == [org_a.id]
    assert {user.organization_id for user in User.objects.all()} == {org_a.id}

    # Defense in depth: manager filters even when the thread-local points
    # elsewhere than the database context, so org A is not leaked.
    set_current_org(org_b.id)
    assert list(Organization.objects.all()) == []


def test_admin_default_manager_is_scoped_by_org() -> None:
    """Django admin reads ``Model._default_manager``; it is tenant-scoped."""
    org_a = create_org("a")
    create_user(org_a, "a@example.com")
    org_b = create_org("b")
    create_user(org_b, "b@example.com")
    set_org_context(org_a.id)

    set_current_org(org_a.id)
    users = User._default_manager.all()

    assert {user.organization_id for user in users} == {org_a.id}
