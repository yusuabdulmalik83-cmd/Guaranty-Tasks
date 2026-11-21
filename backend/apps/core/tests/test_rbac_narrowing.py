from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus
from apps.users.models import AdminRole
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.services import WithdrawalService


def _make_task(**overrides):
    defaults = dict(
        title="Task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("1.00"),
        status=TaskStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_finance_can_process_withdrawals_but_not_manage_tasks():
    finance = make_admin_user("finance@example.com", role=AdminRole.FINANCE)
    client = auth_client(APIClient(), finance)

    task_response = client.post(
        "/api/v1/admin/tasks/",
        {"title": "x", "description": "d", "category": TaskCategory.OTHER, "reward_amount": "1.00"},
        format="json",
    )
    assert task_response.status_code == 403

    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("50.00"))
    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details={"paypal_email": "x@example.com"}
    )
    approve_response = client.post(f"/api/v1/admin/withdrawals/{withdrawal.id}/approve/")
    assert approve_response.status_code == 200


@pytest.mark.django_db
def test_moderator_can_approve_submissions_but_not_process_withdrawals():
    moderator = make_admin_user("mod@example.com", role=AdminRole.MODERATOR)
    client = auth_client(APIClient(), moderator)

    user = make_active_user()
    task = _make_task()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    approve_response = client.post(f"/api/v1/admin/submissions/{submission.id}/approve/")
    assert approve_response.status_code == 200

    withdrawal_list_response = client.get("/api/v1/admin/withdrawals/")
    assert withdrawal_list_response.status_code == 403


@pytest.mark.django_db
def test_admin_role_can_manage_tasks_but_not_wallet():
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    client = auth_client(APIClient(), admin)

    task_response = client.post(
        "/api/v1/admin/tasks/",
        {"title": "x", "description": "d", "category": TaskCategory.OTHER, "reward_amount": "1.00"},
        format="json",
    )
    assert task_response.status_code == 201

    wallet_response = client.get("/api/v1/admin/wallet/transactions/")
    assert wallet_response.status_code == 403


@pytest.mark.django_db
def test_super_admin_bypasses_every_role_gate():
    super_admin = make_admin_user("super@example.com", role=AdminRole.SUPER_ADMIN)
    client = auth_client(APIClient(), super_admin)

    assert client.get("/api/v1/admin/wallet/transactions/").status_code == 200
    assert client.get("/api/v1/admin/withdrawals/").status_code == 200
    assert client.get("/api/v1/admin/submissions/").status_code == 200
    assert client.get("/api/v1/admin/tasks/").status_code == 200
    assert client.get("/api/v1/admin/fraud/events/").status_code == 200
    assert client.get("/api/v1/admin/users/").status_code == 200
    assert client.get("/api/v1/admin/settings/").status_code == 200
