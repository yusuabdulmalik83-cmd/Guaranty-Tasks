import pytest
from rest_framework.test import APIClient

from apps.core.models import SystemSetting
from apps.core.testing import auth_client, make_admin_user
from apps.users.models import AdminRole


@pytest.mark.django_db
def test_super_admin_can_create_and_list_settings():
    super_admin = make_admin_user(role=AdminRole.SUPER_ADMIN)
    client = auth_client(APIClient(), super_admin)

    create_response = client.post(
        "/api/v1/admin/settings/",
        {"key": "maintenance mode", "value": "false", "description": "Global maintenance flag"},
        format="json",
    )
    assert create_response.status_code == 201
    assert create_response.data["key"] == "MAINTENANCE_MODE"  # normalized

    list_response = client.get("/api/v1/admin/settings/")
    assert list_response.status_code == 200
    assert list_response.data["count"] == 1


@pytest.mark.django_db
def test_plain_admin_cannot_manage_settings():
    admin = make_admin_user(role=AdminRole.ADMIN)
    client = auth_client(APIClient(), admin)
    response = client.get("/api/v1/admin/settings/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_updating_a_setting_records_who_changed_it():
    super_admin = make_admin_user(role=AdminRole.SUPER_ADMIN)
    setting = SystemSetting.objects.create(key="FEATURE_X_ENABLED", value="false")
    client = auth_client(APIClient(), super_admin)

    response = client.patch(
        f"/api/v1/admin/settings/{setting.key}/", {"value": "true"}, format="json"
    )
    assert response.status_code == 200
    assert response.data["value"] == "true"
    assert response.data["updated_by"] == str(super_admin.id)
