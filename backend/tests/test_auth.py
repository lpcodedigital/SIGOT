"""Authentication endpoint tests (CA-01 refresh rotation, CA-02 logout revoke)."""

import uuid

import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.core.auth_views import AUDIT_ACCION_LOGIN_FAIL, AUDIT_ACCION_LOGIN_OK
from apps.core.models import AuditLog, Organization, User

pytestmark = pytest.mark.django_db

PASSWORD = "s3cret-password"


def _set_org(value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [value])


def _make_user(slug: str = "org-a", email: str = "admin@example.com") -> User:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    _set_org(str(org.id))
    with transaction.atomic():
        org.save()
    return User.objects.create_user(
        email=email, password=PASSWORD, organization=org, role=User.Role.ADMIN
    )


def _login(client: APIClient, email: str = "admin@example.com", password: str = PASSWORD):
    return client.post("/api/v1/auth/login", {"email": email, "password": password}, format="json")


def test_login_returns_access_and_secure_httponly_refresh_cookie() -> None:
    _make_user()
    _set_org("")
    client = APIClient()

    response = _login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["access"]
    assert body["user"] == {
        "email": "admin@example.com",
        "role": "admin",
        "organization": {"slug": "org-a", "nombre": "Org org-a"},
    }

    cookie = response.cookies["refresh"]
    assert cookie.value
    assert cookie["httponly"] in (True, "True")
    assert cookie["secure"] in (True, "True")
    assert cookie["samesite"] == "Lax"
    assert cookie["path"] == "/api/v1/auth"


def test_login_rejects_bad_password() -> None:
    _make_user()
    _set_org("")
    client = APIClient()

    response = _login(client, password="wrong-password")

    assert response.status_code == 401
    assert "refresh" not in response.cookies


def test_refresh_rotates_and_blacklists_previous_token() -> None:
    _make_user()
    _set_org("")
    client = APIClient()

    login = _login(client)
    old_refresh = login.cookies["refresh"].value

    rotated = client.post("/api/v1/auth/refresh", format="json")

    assert rotated.status_code == 200
    assert rotated.json()["access"]
    new_refresh = rotated.cookies["refresh"].value
    assert new_refresh
    assert new_refresh != old_refresh

    # Reusing the rotated (now blacklisted) token must be rejected.
    client.cookies["refresh"] = old_refresh
    reused = client.post("/api/v1/auth/refresh", format="json")

    assert reused.status_code == 401


def test_logout_revokes_refresh_server_side_even_without_client_cookie() -> None:
    _make_user()
    _set_org("")
    client = APIClient()

    login = _login(client)
    captured = login.cookies["refresh"].value

    logout = client.post("/api/v1/auth/logout", format="json")

    assert logout.status_code == 200
    assert logout.cookies["refresh"].value == ""

    # Server-side revocation: the captured token is blacklisted even though the
    # client "forgot" its cookie, so replaying it fails.
    client.cookies["refresh"] = captured
    replay = client.post("/api/v1/auth/refresh", format="json")

    assert replay.status_code == 401


def test_refresh_without_cookie_is_rejected() -> None:
    client = APIClient()

    response = client.post("/api/v1/auth/refresh", format="json")

    assert response.status_code == 401


def test_me_returns_profile_with_bearer_access_token() -> None:
    _make_user()
    _set_org("")
    client = APIClient()

    access = _login(client).json()["access"]
    response = client.get("/api/v1/auth/me", HTTP_AUTHORIZATION=f"Bearer {access}")

    assert response.status_code == 200
    assert response.json() == {
        "email": "admin@example.com",
        "role": "admin",
        "organization": {"slug": "org-a", "nombre": "Org org-a"},
    }


def test_me_without_token_is_rejected() -> None:
    client = APIClient()

    response = client.get("/api/v1/auth/me")

    assert response.status_code in (401, 403)


def test_successful_login_is_written_to_audit_log() -> None:
    user = _make_user()
    _set_org("")
    client = APIClient()

    assert _login(client).status_code == 200

    _set_org(str(user.organization_id))
    entry = AuditLog.objects.get(accion=AUDIT_ACCION_LOGIN_OK)
    assert entry.organization_id == user.organization_id
    assert entry.user_id == user.id
    assert entry.entidad == "usuario"
    assert entry.entity_id == str(user.id)
    assert entry.payload["email"] == user.email
    assert entry.payload["resultado"] == "exito"


def test_failed_login_is_written_to_audit_log() -> None:
    user = _make_user()
    _set_org("")
    client = APIClient()

    assert _login(client, password="wrong-password").status_code == 401

    _set_org(str(user.organization_id))
    entry = AuditLog.objects.get(accion=AUDIT_ACCION_LOGIN_FAIL)
    assert entry.organization_id == user.organization_id
    assert entry.user_id is None
    assert entry.entity_id == str(user.id)
    assert entry.payload["email"] == user.email
    assert entry.payload["resultado"] == "fallo"
