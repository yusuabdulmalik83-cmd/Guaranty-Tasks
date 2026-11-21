import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole, UserStatus


@pytest.mark.django_db
def test_support_can_list_and_view_users_but_not_suspend():
    target = make_active_user("target@example.com")
    support = make_admin_user("support@example.com", role=AdminRole.SUPPORT)
    client = auth_client(APIClient(), support)

    list_response = client.get("/api/v1/admin/users/")
    assert list_response.status_code == 200

    detail_response = client.get(f"/api/v1/admin/users/{target.id}/")
    assert detail_response.status_code == 200

    suspend_response = client.post(f"/api/v1/admin/users/{target.id}/suspend/", {"reason": "test"}, format="json")
    assert suspend_response.status_code == 403


@pytest.mark.django_db
def test_admin_can_suspend_and_reactivate_a_user():
    target = make_active_user("target@example.com")
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    client = auth_client(APIClient(), admin)

    suspend_response = client.post(f"/api/v1/admin/users/{target.id}/suspend/", {"reason": "fraud suspected"}, format="json")
    assert suspend_response.status_code == 200
    assert suspend_response.data["status"] == UserStatus.SUSPENDED
    assert AuditLog.objects.filter(action="user.suspend", target_id=str(target.id)).exists()

    reactivate_response = client.post(f"/api/v1/admin/users/{target.id}/reactivate/")
    assert reactivate_response.status_code == 200
    assert reactivate_response.data["status"] == UserStatus.ACTIVE
    assert AuditLog.objects.filter(action="user.reactivate", target_id=str(target.id)).exists()


@pytest.mark.django_db
def test_admin_cannot_suspend_their_own_account():
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    client = auth_client(APIClient(), admin)

    response = client.post(f"/api/v1/admin/users/{admin.id}/suspend/", {"reason": "oops"}, format="json")
    assert response.status_code == 400
    assert response.data["error"]["code"] == "user_admin_action_not_allowed"


@pytest.mark.django_db
def test_only_super_admin_can_assign_roles():
    target = make_active_user("target@example.com")
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    super_admin = make_admin_user("super@example.com", role=AdminRole.SUPER_ADMIN)

    admin_client = auth_client(APIClient(), admin)
    denied = admin_client.post(
        f"/api/v1/admin/users/{target.id}/assign-role/", {"admin_role": AdminRole.MODERATOR}, format="json"
    )
    assert denied.status_code == 403

    super_client = auth_client(APIClient(), super_admin)
    allowed = super_client.post(
        f"/api/v1/admin/users/{target.id}/assign-role/", {"admin_role": AdminRole.MODERATOR}, format="json"
    )
    assert allowed.status_code == 200
    assert allowed.data["admin_role"] == AdminRole.MODERATOR
    assert AuditLog.objects.filter(action="user.assign_role", target_id=str(target.id)).exists()


@pytest.mark.django_db
def test_super_admin_cannot_change_their_own_role():
    super_admin = make_admin_user("super@example.com", role=AdminRole.SUPER_ADMIN)
    client = auth_client(APIClient(), super_admin)

    response = client.post(
        f"/api/v1/admin/users/{super_admin.id}/assign-role/", {"admin_role": None}, format="json"
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "user_admin_action_not_allowed"


@pytest.mark.django_db
def test_regular_user_cannot_access_user_admin_endpoints():
    user = make_active_user()
    client = auth_client(APIClient(), user)
    response = client.get("/api/v1/admin/users/")
    assert response.status_code == 403
