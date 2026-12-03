"""Smoke test for the health check endpoint."""

import pytest
from django.test import Client


@pytest.mark.django_db
def test_health_ok() -> None:
    response = Client().get("/api/v1/health/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["db"] == "ok"
    assert payload["version"]
