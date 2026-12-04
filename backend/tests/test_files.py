"""CA-02 tests: upload, signed download, expiration, signature and org isolation.

Feature 03 TASK-02. Exercises the full path with the local storage backend in a
temporary root: a committed ``StoredFile`` row per organization (RLS), a signed
URL that works, and the three failure controls — expired URL, forged signature
and a file/signature belonging to another organization.
"""

import hashlib
import time
import uuid
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from PIL import Image
from rest_framework.test import APIClient

from apps.core.files.base import get_storage
from apps.core.files.signing import compute_signature
from apps.core.models import Organization, StoredFile, User

pytestmark = pytest.mark.django_db(transaction=True)

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


@pytest.fixture(autouse=True)
def storage_root(settings, tmp_path):
    settings.FILES_STORAGE_ROOT = str(tmp_path)
    settings.FILE_URL_TTL_SECONDS = 300
    return tmp_path


def _set_org(org_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def _make_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(org.id)
        org.save()
    return org


def _make_user(org: Organization, email: str, role: str = User.Role.ADMIN) -> User:
    with transaction.atomic():
        _set_org(org.id)
        return User.objects.create_user(email=email, password="secret", organization=org, role=role)


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _upload(
    client: APIClient,
    *,
    name="cartel.pdf",
    content=PDF_BYTES,
    content_type="application/pdf",
):
    return client.post(
        "/api/v1/files",
        {"archivo": SimpleUploadedFile(name, content, content_type=content_type)},
        format="multipart",
    )


def _stored(file_id) -> StoredFile:
    return StoredFile.objects.get(pk=file_id)


def _download(client: APIClient, file_id, organization_id, *, exp=None):
    if exp is None:
        exp = int(time.time()) + 60
    signature = compute_signature(file_id, organization_id, exp)
    return client.get(f"/api/v1/files/{file_id}/download?exp={exp}&sig={signature}")


def test_upload_stores_metadata_and_signed_download_returns_content() -> None:
    org = _make_org("acme")
    user = _make_user(org, "admin@example.com")

    response = _upload(_client(user))

    assert response.status_code == 201
    payload = response.json()
    assert payload["mime"] == "application/pdf"
    assert payload["nombre_original"] == "cartel.pdf"
    assert payload["download_url"].startswith(f"/api/v1/files/{payload['id']}/download?")

    with transaction.atomic():
        _set_org(org.id)
        stored = _stored(payload["id"])
        assert stored.organization_id == org.id
        assert stored.subido_por_id == user.id
        assert stored.tamano == len(PDF_BYTES)
        assert stored.sha256 == hashlib.sha256(PDF_BYTES).hexdigest()
        assert get_storage().open(stored.path) == PDF_BYTES

    download = _client(user).get(payload["download_url"])
    assert download.status_code == 200
    assert download["Content-Type"] == "application/pdf"
    assert b"".join(download.streaming_content) == PDF_BYTES


def test_expired_url_returns_410() -> None:
    org = _make_org("acme")
    user = _make_user(org, "admin@example.com")
    file_id = uuid.UUID(_upload(_client(user)).json()["id"])

    expired = _download(_client(user), file_id, org.id, exp=int(time.time()) - 1)

    assert expired.status_code == 410


def test_forged_signature_returns_403() -> None:
    org = _make_org("acme")
    user = _make_user(org, "admin@example.com")
    file_id = _upload(_client(user)).json()["id"]
    exp = int(time.time()) + 60

    response = _client(user).get(f"/api/v1/files/{file_id}/download?exp={exp}&sig={'0' * 64}")

    assert response.status_code == 403


def test_url_signed_for_another_org_is_rejected() -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")
    admin_a = _make_user(org_a, "a-admin@example.com")
    admin_b = _make_user(org_b, "b-admin@example.com")
    file_id = uuid.UUID(_upload(_client(admin_b)).json()["id"])

    # Signed with org B, presented by a member of org A.
    cross = _download(_client(admin_a), file_id, org_b.id)

    assert cross.status_code == 403


def test_file_of_another_org_is_not_accessible() -> None:
    org_a = _make_org("a")
    org_b = _make_org("b")
    admin_a = _make_user(org_a, "a-admin@example.com")
    admin_b = _make_user(org_b, "b-admin@example.com")
    file_id = uuid.UUID(_upload(_client(admin_b)).json()["id"])

    # Validly signed for the caller's org, but the row belongs to org B.
    response = _download(_client(admin_a), file_id, org_a.id)

    assert response.status_code == 404


def test_image_is_downscaled_and_recompressed_before_storage() -> None:
    org = _make_org("acme")
    user = _make_user(org, "admin@example.com")
    buffer = BytesIO()
    Image.new("RGB", (3000, 2000), (10, 20, 30)).save(buffer, format="JPEG")

    response = _upload(
        _client(user),
        name="foto.jpg",
        content=buffer.getvalue(),
        content_type="image/jpeg",
    )

    assert response.status_code == 201
    assert response.json()["mime"] == "image/jpeg"

    with transaction.atomic():
        _set_org(org.id)
        stored = _stored(response.json()["id"])
        raw = get_storage().open(stored.path)

    with Image.open(BytesIO(raw)) as stored_image:
        assert stored_image.format == "JPEG"
        assert max(stored_image.size) <= 1920


def test_unsupported_file_type_is_rejected() -> None:
    org = _make_org("acme")
    user = _make_user(org, "admin@example.com")

    response = _upload(_client(user), name="nota.txt", content=b"hola", content_type="text/plain")

    assert response.status_code == 400


def test_viewer_cannot_upload() -> None:
    org = _make_org("acme")
    viewer = _make_user(org, "visor@example.com", role=User.Role.VISOR)

    response = _upload(_client(viewer))

    assert response.status_code == 403
