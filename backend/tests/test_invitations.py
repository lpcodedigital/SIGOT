"""Invitation and registration tests (CA-04: single-use, hashed, expiring tokens)."""

import hashlib
import re
import uuid
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.invitations import hash_token
from apps.core.models import Invitation, Organization, User

pytestmark = pytest.mark.django_db


def _set_org(value: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [value])


def _create_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    _set_org(str(org.id))
    with transaction.atomic():
        org.save()
    return org


def _create_invitation(
    org: Organization,
    token: str,
    *,
    email: str = "invitee@example.com",
    role: str = "editor",
    expires_at=None,
) -> Invitation:
    _set_org(str(org.id))
    with transaction.atomic():
        return Invitation.objects.create(
            organization=org,
            email=email,
            role=role,
            token_hash=hash_token(token),
            expires_at=expires_at or (timezone.now() + timedelta(hours=72)),
        )


def _extract_token(output: str) -> str:
    match = re.search(r"Token: (\S+)", output)
    assert match, output
    return match.group(1)


def _register(client: APIClient, token: str, password: str = "s3cret-password"):
    return client.post(
        "/api/v1/auth/register", {"token": token, "password": password}, format="json"
    )


def test_create_invitation_command_stores_only_the_hash() -> None:
    org = _create_org("acme")
    _set_org("")

    out = StringIO()
    call_command(
        "create_invitation",
        org="acme",
        email="new@example.com",
        role="editor",
        stdout=out,
    )
    token = _extract_token(out.getvalue())

    _set_org(str(org.id))
    invitation = Invitation.objects.get(email="new@example.com")

    assert invitation.token_hash == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert invitation.token_hash != token
    assert invitation.used_at is None
    assert invitation.expires_at > timezone.now()
    assert Invitation.objects.filter(token_hash=token).count() == 0


def test_registration_consumes_invitation_once_and_creates_active_user() -> None:
    org = _create_org("acme")
    _set_org("")
    out = StringIO()
    call_command(
        "create_invitation",
        org="acme",
        email="new@example.com",
        role="editor",
        stdout=out,
    )
    token = _extract_token(out.getvalue())

    _set_org("")
    client = APIClient()
    response = _register(client, token)

    assert response.status_code == 201
    assert response.json() == {
        "email": "new@example.com",
        "role": "editor",
        "organization": {"slug": "acme", "nombre": "Org acme"},
    }

    _set_org(str(org.id))
    user = User.objects.get(email="new@example.com")
    assert user.is_active
    assert user.role == User.Role.EDITOR
    assert user.organization_id == org.id

    invitation = Invitation.objects.get(email="new@example.com")
    assert invitation.used_at is not None

    # One single use: replaying the same token must be rejected.
    _set_org("")
    replay = _register(client, token, password="another-password")

    assert replay.status_code == 400


def test_expired_invitation_is_rejected() -> None:
    org = _create_org("acme")
    token = "expired-token"
    _create_invitation(org, token, expires_at=timezone.now() - timedelta(minutes=1))

    _set_org("")
    response = _register(APIClient(), token)

    assert response.status_code == 400

    _set_org(str(org.id))
    assert not User.objects.filter(email="invitee@example.com").exists()


def test_unknown_token_is_rejected() -> None:
    _create_org("acme")
    _set_org("")

    response = _register(APIClient(), "does-not-exist")

    assert response.status_code == 400


def test_registration_requires_token_and_password() -> None:
    _create_org("acme")
    _set_org("")

    response = APIClient().post("/api/v1/auth/register", {"token": "abc"}, format="json")

    assert response.status_code == 400
