"""Role permission tests (CA-03: viewers are read-only)."""

import pytest
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.core.models import User
from apps.core.permissions import IsAdmin, IsEditor, IsViewer

UNSAFE_METHODS = ["post", "put", "patch", "delete"]


def _user(role: str) -> User:
    return User(role=role)


def _probe(permission):
    class _ProbeView(APIView):
        permission_classes = [permission]

        def get(self, request):
            return Response(status=200)

        def post(self, request):
            return Response(status=201)

        def put(self, request):
            return Response(status=200)

        def patch(self, request):
            return Response(status=200)

        def delete(self, request):
            return Response(status=204)

    return _ProbeView.as_view()


def _call(permission, method: str, role: str) -> int:
    request = getattr(APIRequestFactory(), method)("/")
    force_authenticate(request, user=_user(role))
    return _probe(permission)(request).status_code


@pytest.mark.parametrize("method", UNSAFE_METHODS)
def test_viewer_is_denied_unsafe_methods(method: str) -> None:
    assert _call(IsViewer, method, User.Role.VISOR) == 403


def test_viewer_can_read() -> None:
    assert _call(IsViewer, "get", User.Role.VISOR) == 200


@pytest.mark.parametrize("method", ["get", "post", "put", "patch", "delete"])
def test_editor_can_read_and_write_through_viewer_permission(method: str) -> None:
    assert _call(IsViewer, method, User.Role.EDITOR) in (200, 201, 204)


@pytest.mark.parametrize("role", [User.Role.VISOR, User.Role.EDITOR])
def test_is_admin_denies_non_admins(role: str) -> None:
    assert _call(IsAdmin, "get", role) == 403


def test_is_admin_allows_admin() -> None:
    assert _call(IsAdmin, "post", User.Role.ADMIN) == 201


def test_is_editor_denies_visor() -> None:
    assert _call(IsEditor, "post", User.Role.VISOR) == 403


@pytest.mark.parametrize("role", [User.Role.ADMIN, User.Role.EDITOR])
def test_is_editor_allows_write_roles(role: str) -> None:
    assert _call(IsEditor, "post", role) == 201
