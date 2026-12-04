"""API tests for the media contacts endpoint (feature 04 TASK-04B).

Covers the nested CRUD under ``/api/v1/prensa/medios/{id}/contactos/``, the
single-``principal`` rule per media outlet (partial unique constraint surfaced
as a friendly 400), the generic channels (phones/emails/social profiles linked
through the ``genericos`` app) and the cleanup of those channels when a contact
or its media outlet is deleted.
"""

import uuid

import pytest
from django.contrib.contenttypes.models import ContentType
from django.db import connection, transaction
from rest_framework.test import APIClient

from apps.catalogos.models import GeoEstado, GeoMunicipio
from apps.core.models import Organization, User
from apps.genericos.models import Correo, RedSocial, Telefono
from apps.prensa.models import Contacto, TipoMedio

pytestmark = pytest.mark.django_db(transaction=True)

BASE = "/api/v1/prensa/medios/"
OWNER = "prensa.contacto"


def _set_org(org_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def _make_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(org.id)
        org.save()
    return org


def _make_user(org: Organization, email: str, role: str = User.Role.EDITOR) -> User:
    with transaction.atomic():
        _set_org(org.id)
        return User.objects.create_user(email=email, password="secret", organization=org, role=role)


def _make_tipo(org: Organization) -> TipoMedio:
    with transaction.atomic():
        _set_org(org.id)
        return TipoMedio.objects.create(organization=org, nombre="Periódico")


def _catalogos() -> GeoMunicipio:
    estado, _ = GeoEstado.objects.get_or_create(cvegeo="31", defaults={"nombre": "Yucatán"})
    municipio, _ = GeoMunicipio.objects.get_or_create(
        cvegeo="31050", defaults={"estado": estado, "nombre": "Mérida"}
    )
    return municipio


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _crear_medio(client: APIClient, tipo: TipoMedio, user: User, **extra) -> dict:
    payload = {
        "nombre": "Diario de Yucatán",
        "tipo_medio": str(tipo.id),
        "responsable": str(user.id),
        "municipio": "31050",
        **extra,
    }
    response = client.post(BASE, payload, format="json")
    assert response.status_code == 201, response.json()
    return response.json()


def _setup(email: str = "editor@example.com", role: str = User.Role.EDITOR):
    _catalogos()
    org = _make_org(f"org-{uuid.uuid4().hex[:8]}")
    user = _make_user(org, email, role)
    tipo = _make_tipo(org)
    client = _client(user)
    medio = _crear_medio(client, tipo, user)
    return org, user, medio, client


def _crear_contacto(client: APIClient, medio_id: str, nombre: str, principal: bool = False) -> dict:
    response = client.post(
        f"{BASE}{medio_id}/contactos/",
        {"nombre": nombre, "principal": principal},
        format="json",
    )
    assert response.status_code == 201, response.json()
    return response.json()


def _crear_canal(client: APIClient, recurso: str, contacto_id: str, **extra) -> dict:
    payload = {"content_type": OWNER, "object_id": str(contacto_id), **extra}
    response = client.post(f"/api/v1/genericos/{recurso}/", payload, format="json")
    assert response.status_code == 201, response.json()
    return response.json()


def _canales_count(org: Organization, contacto_id: str) -> int:
    content_type = ContentType.objects.get_for_model(Contacto)
    with transaction.atomic():
        _set_org(org.id)
        total = 0
        for model in (Telefono, Correo, RedSocial):
            total += model.objects.filter(
                content_type=content_type, object_id=str(contacto_id)
            ).count()
        return total


def test_contactos_crud_y_canales_genericos() -> None:
    org, _, medio, client = _setup()
    base = f"{BASE}{medio['id']}/contactos/"

    creado = _crear_contacto(client, medio["id"], "Ana Pérez", principal=True)
    assert creado["principal"] is True
    assert creado["telefonos"] == []

    listing = client.get(base)
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    detalle_url = f"{base}{creado['id']}/"
    assert client.get(detalle_url).status_code == 200

    _crear_canal(client, "telefonos", creado["id"], numero="9991234567", principal=True)
    _crear_canal(client, "correos", creado["id"], usuario="ana", dominio="gmail", principal=True)
    _crear_canal(
        client,
        "redes-sociales",
        creado["id"],
        tipo=RedSocial.Tipo.FACEBOOK,
        url_o_usuario="https://facebook.com/ana",
        principal=True,
    )

    detalle = client.get(detalle_url).json()
    assert len(detalle["telefonos"]) == 1
    assert detalle["telefonos"][0]["numero"] == "9991234567"
    assert len(detalle["correos"]) == 1
    assert detalle["correos"][0]["usuario"] == "ana"
    assert len(detalle["redes"]) == 1
    assert detalle["redes"][0]["tipo"] == RedSocial.Tipo.FACEBOOK

    edited = client.patch(detalle_url, {"nombre": "Ana P. García"}, format="json")
    assert edited.status_code == 200, edited.json()
    assert edited.json()["nombre"] == "Ana P. García"

    deleted = client.delete(detalle_url)
    assert deleted.status_code == 204
    assert client.get(base).json()["count"] == 0
    assert _canales_count(org, creado["id"]) == 0


def test_solo_un_contacto_principal_por_medio() -> None:
    _, _, medio, client = _setup()
    base = f"{BASE}{medio['id']}/contactos/"

    primero = _crear_contacto(client, medio["id"], "Primero", principal=True)
    duplicado = client.post(base, {"nombre": "Segundo", "principal": True}, format="json")
    assert duplicado.status_code == 400
    assert "principal" in duplicado.json()

    secundario = _crear_contacto(client, medio["id"], "Secundario", principal=False)

    promover = client.patch(f"{base}{secundario['id']}/", {"principal": True}, format="json")
    assert promover.status_code == 400
    assert "principal" in promover.json()

    editar_principal = client.patch(
        f"{base}{primero['id']}/", {"nombre": "Principal"}, format="json"
    )
    assert editar_principal.status_code == 200, editar_principal.json()


def test_contactos_no_son_visibles_para_otra_organizacion() -> None:
    _, _, medio_a, client_a = _setup("a@example.com")
    contacto_a = _crear_contacto(client_a, medio_a["id"], "Contacto A", principal=True)

    _, _, _, client_b = _setup("b@example.com")

    assert client_b.get(f"{BASE}{medio_a['id']}/contactos/").status_code == 404
    assert (
        client_b.delete(f"{BASE}{medio_a['id']}/contactos/{contacto_a['id']}/").status_code == 404
    )


def test_eliminar_medio_limpia_contactos_y_canales() -> None:
    org, admin, medio, client = _setup("admin@example.com", role=User.Role.ADMIN)
    contacto = _crear_contacto(client, medio["id"], "Ana", principal=True)
    _crear_canal(client, "telefonos", contacto["id"], numero="9990000000", principal=True)

    client.post(f"{BASE}{medio['id']}/archivar/")
    response = client.delete(
        f"{BASE}{medio['id']}/", {"folio_confirmacion": medio["folio"]}, format="json"
    )
    assert response.status_code == 204, response.content

    with transaction.atomic():
        _set_org(org.id)
        assert Contacto.objects.filter(medio_id=medio["id"]).count() == 0
    assert _canales_count(org, contacto["id"]) == 0
