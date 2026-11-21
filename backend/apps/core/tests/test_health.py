from unittest.mock import patch

import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_check_returns_healthy_when_database_and_redis_are_up():
    # Redis isn't guaranteed to be running wherever `pytest` happens to be
    # invoked (a plain local run without docker-compose, some CI setups)
    # even though a real deployment always has it — mocked here so this
    # test verifies the endpoint's logic, not the surrounding environment.
    with patch("apps.core.views._check_redis", return_value=True):
        response = APIClient().get("/health/")
    assert response.status_code == 200
    assert response.data["status"] == "healthy"
    assert response.data["database"] is True
    assert response.data["redis"] is True


@pytest.mark.django_db
def test_health_check_reports_unhealthy_when_redis_is_down():
    with patch("apps.core.views._check_redis", return_value=False):
        response = APIClient().get("/health/")
    assert response.status_code == 503
    assert response.data["status"] == "unhealthy"
    assert response.data["redis"] is False


@pytest.mark.django_db
def test_health_check_reports_unhealthy_when_database_is_down():
    with patch("apps.core.views._check_database", return_value=False), patch(
        "apps.core.views._check_redis", return_value=True
    ):
        response = APIClient().get("/health/")
    assert response.status_code == 503
    assert response.data["status"] == "unhealthy"
    assert response.data["database"] is False
