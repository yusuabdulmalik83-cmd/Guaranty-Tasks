from decimal import Decimal
from unittest.mock import patch

import pytest

from apps.core.testing import make_active_user, make_admin_user
from apps.fraud.services import FraudService
from apps.notifications.models import Notification, NotificationType
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus
from apps.users.models import UserStatus
from apps.withdrawals.services import WithdrawalService
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService


def _make_task(**overrides):
    defaults = dict(
        title="Task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("2.00"),
        status=TaskStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_approving_a_submission_notifies_task_approved_and_reward_received():
    user = make_active_user()
    admin = make_admin_user()
    task = _make_task()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    types = set(Notification.objects.filter(user=user).values_list("notification_type", flat=True))
    assert NotificationType.TASK_APPROVED in types
    assert NotificationType.REWARD_RECEIVED in types


@pytest.mark.django_db
def test_rejecting_a_submission_notifies_task_rejected_only():
    user = make_active_user()
    admin = make_admin_user()
    task = _make_task()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    SubmissionService.reject(submission_id=submission.id, admin_user=admin, reason="invalid")

    types = set(Notification.objects.filter(user=user).values_list("notification_type", flat=True))
    assert types == {NotificationType.TASK_REJECTED}


@pytest.mark.django_db
def test_referral_reward_transaction_notifies_referral_reward():
    referrer = make_active_user("referrer@example.com")
    WalletService.record_transaction(
        user=referrer, transaction_type=TransactionType.REFERRAL_REWARD, amount=Decimal("0.50")
    )
    assert Notification.objects.filter(user=referrer, notification_type=NotificationType.REFERRAL_REWARD).exists()


@pytest.mark.django_db
def test_internal_transaction_types_do_not_trigger_a_notification():
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("5.00"))
    # BONUS isn't in the blueprint's notification list, so no notification
    # is expected for it — only TASK_REWARD/REFERRAL_REWARD are mapped.
    assert not Notification.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_withdrawal_lifecycle_notifies_at_each_stage():
    user = make_active_user()
    admin = make_admin_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("100.00"))

    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details={"paypal_email": "x@example.com"}
    )
    assert Notification.objects.filter(user=user, notification_type=NotificationType.WITHDRAWAL_REQUESTED).exists()

    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)
    assert Notification.objects.filter(user=user, notification_type=NotificationType.WITHDRAWAL_APPROVED).exists()


@pytest.mark.django_db
def test_withdrawal_rejection_notifies_withdrawal_rejected():
    user = make_active_user()
    admin = make_admin_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("100.00"))
    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details={"paypal_email": "x@example.com"}
    )
    WithdrawalService.reject(withdrawal_id=withdrawal.id, admin_user=admin, reason="bad details")
    assert Notification.objects.filter(user=user, notification_type=NotificationType.WITHDRAWAL_REJECTED).exists()


@pytest.mark.django_db
def test_new_device_login_notifies_security_warning():
    from rest_framework.test import APIClient

    user = make_active_user()
    APIClient().post("/api/v1/auth/login/", {"email": user.email, "password": "Str0ng-Passw0rd!"}, format="json")
    assert Notification.objects.filter(user=user, notification_type=NotificationType.SECURITY_WARNING).exists()


@pytest.mark.django_db
def test_non_user_facing_security_events_do_not_notify():
    user = make_active_user()
    FraudService.record_event(user=user, event_type="RAPID_ACCOUNT_CREATION", points=25, description="x")
    assert not Notification.objects.filter(user=user, notification_type=NotificationType.SECURITY_WARNING).exists()


@pytest.mark.django_db
def test_publishing_a_task_broadcasts_to_active_verified_users_only():
    from apps.users.models import User

    active_user = make_active_user("active@example.com")
    unverified = User.objects.create_user(email="unverified@example.com", password="x", full_name="U")
    suspended = make_active_user("suspended@example.com")
    suspended.status = UserStatus.SUSPENDED
    suspended.save(update_fields=["status"])

    admin = make_admin_user()
    from apps.core.testing import auth_client
    from rest_framework.test import APIClient

    client = auth_client(APIClient(), admin)
    response = client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "Brand new task",
            "description": "d",
            "category": TaskCategory.OTHER,
            "reward_amount": "3.00",
            "status": TaskStatus.ACTIVE,
        },
        format="json",
    )
    assert response.status_code == 201

    notified_user_ids = set(
        Notification.objects.filter(notification_type=NotificationType.TASK_AVAILABLE).values_list(
            "user_id", flat=True
        )
    )
    assert active_user.id in notified_user_ids
    assert unverified.id not in notified_user_ids
    assert suspended.id not in notified_user_ids


@pytest.mark.django_db
def test_notification_failure_does_not_break_submission_approval():
    """A bug in the notification layer must never roll back the business
    action that triggered it.
    """
    user = make_active_user()
    admin = make_admin_user()
    task = _make_task()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    with patch("apps.notifications.receivers.NotificationService.notify", side_effect=RuntimeError("boom")):
        approved = SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    assert approved.status == "APPROVED"
    # The reward itself (a separate receiver on the same signal) still went through.
    assert WalletService.get_or_create_wallet(user).balance == Decimal("2.00")
