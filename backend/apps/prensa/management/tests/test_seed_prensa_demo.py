"""CA-08 tests for the synthetic media directory seed."""

import uuid

import pytest
from django.core.management import call_command
from django.db import connection, transaction

from apps.core.models import Organization, User
from apps.prensa.management.commands.seed_prensa_demo import TOTAL
from apps.prensa.models import Medio, TipoMedio

pytestmark = pytest.mark.django_db(transaction=True)


def _set_org(org_id) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.current_org_id', %s, true)", [str(org_id)])


def _make_org(slug: str) -> Organization:
    org = Organization(id=uuid.uuid4(), nombre=f"Org {slug}", slug=slug, config={})
    with transaction.atomic():
        _set_org(org.id)
        org.save()
    return org


def _make_user(org: Organization) -> User:
    with transaction.atomic():
        _set_org(org.id)
        return User.objects.create_user(
            email="admin@example.com",
            password="secret",
            organization=org,
            role=User.Role.ADMIN,
        )


def _medios(org: Organization) -> list[Medio]:
    with transaction.atomic():
        _set_org(org.id)
        return list(Medio.objects.filter(organization=org))


def test_ca08_seed_creates_synthetic_variety_and_is_idempotent() -> None:
    org = _make_org("seed")
    _make_user(org)

    call_command("seed_prensa_demo", org=org.slug, verbosity=0)
    medios = _medios(org)

    assert len(medios) == TOTAL
    assert {medio.estatus for medio in medios} == set(Medio.Estatus.values)
    assert {medio.postura for medio in medios} == set(Medio.Postura.values)
    assert len({medio.tipo_medio_id for medio in medios}) == len(TipoMedio.DEFAULTS)
    assert len({medio.municipio_id for medio in medios}) >= 10
    assert len({medio.folio for medio in medios}) == TOTAL
    assert all(medio.organization_id == org.id for medio in medios)

    call_command("seed_prensa_demo", org=org.slug, verbosity=0)
    assert len(_medios(org)) == TOTAL
