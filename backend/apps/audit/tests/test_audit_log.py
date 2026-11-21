import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.audit.services import AuditService
from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole


@pytest.mark.django_db
def test_audit_service_creates_entry_with_expected_fields():
    admin = make_admin_user()
    entry = AuditService.log(
        actor=admin, action="task.create", target_type="task", target_id="abc-123", metadata={"title": "x"}
    )
    assert entry.actor_id == admin.id
    assert entry.action == "task.create"
    assert entry.target_type == "task"
    assert entry.target_id == "abc-123"
    assert entry.metadata == {"title": "x"}


@pytest.mark.django_db
def test_audit_log_is_immutable():
    admin = make_admin_user()
    entry = AuditService.log(actor=admin, action="task.create")

    entry.action = "tampered"
    with pytest.raises(ValueError):
        entry.save()

    with pytest.raises(ValueError):
        entry.delete()


@pytest.mark.django_db
def test_audit_log_survives_actor_deletion():
    admin = make_admin_user()
    entry = AuditService.log(actor=admin, action="task.create")
    admin_id = admin.id
    admin.delete()

    entry.refresh_from_db()
    assert entry.actor is None  # SET_NULL, but the row itself persists
    assert AuditLog.objects.filter(id=entry.id).exists()


@pytest.mark.django_db
def test_only_admin_role_and_above_can_view_audit_logs():
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    finance = make_admin_user("finance@example.com", role=AdminRole.FINANCE)
    AuditService.log(actor=admin, action="task.create")

    admin_response = auth_client(APIClient(), admin).get("/api/v1/admin/audit-logs/")
    assert admin_response.status_code == 200

    finance_response = auth_client(APIClient(), finance).get("/api/v1/admin/audit-logs/")
    assert finance_response.status_code == 403


@pytest.mark.django_db
def test_regular_user_cannot_view_audit_logs():
    user = make_active_user()
    response = auth_client(APIClient(), user).get("/api/v1/admin/audit-logs/")
    assert response.status_code == 403
