import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.notifications.models import NotificationType
from apps.notifications.services import NotificationService
from apps.users.models import AdminRole


@pytest.mark.django_db
def test_notification_list_is_scoped_to_the_requesting_user():
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    NotificationService.notify(
        user=owner, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )
    NotificationService.notify(
        user=other, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )

    client = auth_client(APIClient(), owner)
    response = client.get("/api/v1/notifications/")
    assert response.status_code == 200
    assert response.data["count"] == 1


@pytest.mark.django_db
def test_mark_notification_read_via_api():
    user = make_active_user()
    notification = NotificationService.notify(
        user=user, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )
    client = auth_client(APIClient(), user)

    response = client.post(f"/api/v1/notifications/{notification.id}/read/")
    assert response.status_code == 200
    assert response.data["is_read"] is True


@pytest.mark.django_db
def test_mark_all_read_via_api():
    user = make_active_user()
    for _ in range(2):
        NotificationService.notify(
            user=user, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
        )
    client = auth_client(APIClient(), user)

    response = client.post("/api/v1/notifications/read-all/")
    assert response.status_code == 200
    assert response.data["marked_read"] == 2


@pytest.mark.django_db
def test_notification_preferences_get_and_update():
    user = make_active_user()
    client = auth_client(APIClient(), user)

    get_response = client.get("/api/v1/notifications/preferences/")
    assert get_response.status_code == 200
    assert get_response.data["email_enabled"] is True

    patch_response = client.patch("/api/v1/notifications/preferences/", {"email_enabled": False}, format="json")
    assert patch_response.status_code == 200
    assert patch_response.data["email_enabled"] is False


@pytest.mark.django_db
def test_admin_can_broadcast_announcement():
    make_active_user("a@example.com")
    make_active_user("b@example.com")
    admin = make_admin_user(role=AdminRole.ADMIN)
    client = auth_client(APIClient(), admin)

    response = client.post(
        "/api/v1/admin/notifications/announce/",
        {"title": "Scheduled maintenance", "message": "We'll be down briefly tonight."},
        format="json",
    )
    assert response.status_code == 201
    assert response.data["recipients_notified"] >= 2
    assert AuditLog.objects.filter(action="notification.announce").exists()


@pytest.mark.django_db
def test_non_admin_cannot_broadcast_announcement():
    user = make_active_user()
    client = auth_client(APIClient(), user)
    response = client.post(
        "/api/v1/admin/notifications/announce/", {"title": "x", "message": "y"}, format="json"
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_finance_role_cannot_broadcast_announcement():
    """Announcements are general administration (IsAdminRole), not
    something the FINANCE role gets by default.
    """
    finance = make_admin_user(role=AdminRole.FINANCE)
    client = auth_client(APIClient(), finance)
    response = client.post(
        "/api/v1/admin/notifications/announce/", {"title": "x", "message": "y"}, format="json"
    )
    assert response.status_code == 403
