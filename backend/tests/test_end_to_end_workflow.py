"""
The blueprint's own final verification checklist, exercised as one
continuous test through the real HTTP-level API wherever practical
(register, verify, login, browse, start, submit proof, admin review,
withdrawal request/review/process) rather than by calling service methods
directly — this is deliberately the one place in the test suite that
plays the part of an actual client hitting the API end to end, since
every other test file already covers its own domain's internals
thoroughly in isolation.

    REGISTER → EMAIL OTP → VERIFY → LOGIN → VIEW TASK → START TASK
    → SUBMIT PROOF → ADMIN VERIFICATION → TASK APPROVED → WALLET REWARD
    → REFERRAL QUALIFICATION → WITHDRAWAL REQUEST → ADMIN REVIEW
    → PAYMENT PROCESSING → PROVIDER CONFIRMATION → PAID

One honest note on scope: with `PAYMENT_PROVIDER=development` (this
project's only configured adapter — see apps.payments), payment
processing and provider confirmation happen synchronously in the same
call — the dev adapter never leaves a withdrawal in PROCESSING awaiting a
separate webhook. The blueprint's checklist lists "Payment Processing"
and "Provider Confirmation" as two steps because that's how a *real*
async provider works; this test's final `process` call covers both at
once for that reason, and the genuinely separate async-confirmation path
(process leaves it PROCESSING, a later webhook call resolves it) is
already covered on its own in apps/payments/tests/test_payment_service.py.
"""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.core.testing import auth_client, make_admin_user
from apps.notifications.models import Notification, NotificationType
from apps.referrals.models import Referral, ReferralStatus
from apps.submissions.models import SubmissionStatus
from apps.tasks.models import TaskCategory
from apps.users.models import AdminRole, User, UserStatus
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.models import WithdrawalStatus

from .conftest import issued_otp_code

PASSWORD = "Str0ng-Passw0rd!"


def _register_and_verify(client, email, mock_bundle, referral_code=None, full_name="Test User"):
    """Runs Register → Email OTP → Verify as real API calls, returning the
    access/refresh tokens from the verify-email response (which logs the
    user in immediately on success, per Phase 2).
    """
    payload = {
        "full_name": full_name,
        "email": email,
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }
    if referral_code:
        payload["referral_code"] = referral_code

    register_response = client.post("/api/v1/auth/register/", payload, format="json")
    assert register_response.status_code == 201, register_response.data

    code = issued_otp_code(mock_bundle)
    verify_response = client.post("/api/v1/auth/verify-email/", {"email": email, "otp": code}, format="json")
    assert verify_response.status_code == 200, verify_response.data
    return verify_response.data["access"], verify_response.data["refresh"]


@pytest.mark.django_db
def test_full_critical_workflow_register_to_paid(_no_real_email_delivery):
    mock_bundle = _no_real_email_delivery
    referrer_client = APIClient()
    user_client = APIClient()

    # --- REGISTER (referrer) -> EMAIL OTP -> VERIFY ---------------------
    _register_and_verify(referrer_client, "referrer@example.com", mock_bundle, full_name="Referrer Person")
    referrer = User.objects.get(email="referrer@example.com")

    # --- REGISTER (main user, referred) -> EMAIL OTP -> VERIFY ----------
    _register_and_verify(
        user_client, "worker@example.com", mock_bundle, referral_code=referrer.referral_code, full_name="Worker Person"
    )
    referral = Referral.objects.get(referred_user__email="worker@example.com")
    assert referral.status == ReferralStatus.PENDING

    # --- LOGIN (explicit, even though verify already returned tokens) --
    login_response = APIClient().post(
        "/api/v1/auth/login/", {"email": "worker@example.com", "password": PASSWORD}, format="json"
    )
    assert login_response.status_code == 200
    user_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['access']}")

    # --- Admin publishes a task (also exercises Phase 9's broadcast) ---
    admin = make_admin_user("admin@example.com", role=AdminRole.ADMIN)
    admin_client = auth_client(APIClient(), admin)
    create_task_response = admin_client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "Follow our page",
            "description": "Follow and engage with our official page.",
            "category": TaskCategory.SOCIAL_MEDIA,
            "reward_amount": "15.00",
            "status": "ACTIVE",
        },
        format="json",
    )
    assert create_task_response.status_code == 201, create_task_response.data
    task_id = create_task_response.data["id"]

    # --- VIEW TASK -------------------------------------------------------
    list_response = user_client.get("/api/v1/tasks/")
    assert list_response.status_code == 200
    assert any(t["id"] == task_id for t in list_response.data["results"])

    # --- START TASK --------------------------------------------------------
    start_response = user_client.post(f"/api/v1/tasks/{task_id}/start/")
    assert start_response.status_code == 201, start_response.data
    submission_id = start_response.data["id"]
    assert start_response.data["status"] == SubmissionStatus.STARTED

    # --- SUBMIT PROOF --------------------------------------------------------
    proof_response = user_client.post(
        f"/api/v1/submissions/{submission_id}/submit-proof/",
        {"proof_url": "https://example.com/screenshot.png"},
        format="json",
    )
    assert proof_response.status_code == 200
    assert proof_response.data["status"] == SubmissionStatus.PENDING

    # --- ADMIN VERIFICATION -> TASK APPROVED --------------------------------
    moderator = make_admin_user("moderator@example.com", role=AdminRole.MODERATOR)
    moderator_client = auth_client(APIClient(), moderator)
    approve_response = moderator_client.post(f"/api/v1/admin/submissions/{submission_id}/approve/")
    assert approve_response.status_code == 200
    assert approve_response.data["status"] == SubmissionStatus.APPROVED

    # --- WALLET REWARD -------------------------------------------------------
    worker = User.objects.get(email="worker@example.com")
    worker_wallet = WalletService.get_or_create_wallet(worker)
    assert worker_wallet.balance == Decimal("15.00")
    assert worker_wallet.transactions.filter(transaction_type=TransactionType.TASK_REWARD).exists()

    # --- REFERRAL QUALIFICATION ----------------------------------------------
    referral.refresh_from_db()
    assert referral.status == ReferralStatus.REWARDED
    referrer_wallet = WalletService.get_or_create_wallet(referrer)
    assert referrer_wallet.balance == Decimal("0.50")

    # --- Notifications fired along the way (spot-check, not exhaustive) ----
    assert Notification.objects.filter(user=worker, notification_type=NotificationType.TASK_APPROVED).exists()
    assert Notification.objects.filter(user=worker, notification_type=NotificationType.REWARD_RECEIVED).exists()
    assert Notification.objects.filter(user=referrer, notification_type=NotificationType.REFERRAL_REWARD).exists()

    # --- WITHDRAWAL REQUEST ---------------------------------------------------
    withdraw_response = user_client.post(
        "/api/v1/withdrawals/request/",
        {
            "amount": "15.00",
            "destination_type": "PAYPAL",
            "destination_details": {"paypal_email": "worker@paypal.example"},
        },
        format="json",
    )
    assert withdraw_response.status_code == 201, withdraw_response.data
    withdrawal_id = withdraw_response.data["id"]
    assert withdraw_response.data["status"] == WithdrawalStatus.PENDING
    assert WalletService.get_or_create_wallet(worker).balance == Decimal("0.00")

    # --- ADMIN REVIEW (finance approves) ---------------------------------------
    finance = make_admin_user("finance@example.com", role=AdminRole.FINANCE)
    finance_client = auth_client(APIClient(), finance)

    approve_withdrawal_response = finance_client.post(f"/api/v1/admin/withdrawals/{withdrawal_id}/approve/")
    assert approve_withdrawal_response.status_code == 200
    assert approve_withdrawal_response.data["status"] == WithdrawalStatus.APPROVED

    # --- PAYMENT PROCESSING -> PROVIDER CONFIRMATION -> PAID -------------------
    # (One call with the development adapter -- see module docstring.)
    process_response = finance_client.post(f"/api/v1/admin/withdrawals/{withdrawal_id}/process/")
    assert process_response.status_code == 200
    assert process_response.data["status"] == WithdrawalStatus.PAID
    assert process_response.data["provider_transaction_id"].startswith("DEV-")

    assert Notification.objects.filter(user=worker, notification_type=NotificationType.WITHDRAWAL_APPROVED).exists()

    # --- Every admin action along the way left an audit trail -----------------
    assert AuditLog.objects.filter(action="task.create", actor=admin).exists()
    assert AuditLog.objects.filter(action="submission.approve", actor=moderator).exists()
    assert AuditLog.objects.filter(action="withdrawal.approve", actor=finance).exists()
    assert AuditLog.objects.filter(action="withdrawal.process", actor=finance).exists()

    # --- Final state sanity check -----------------------------------------------
    worker.refresh_from_db()
    assert worker.status == UserStatus.ACTIVE
    assert worker.is_email_verified is True


@pytest.mark.django_db
def test_critical_workflow_rejection_path_never_pays_a_reward(_no_real_email_delivery):
    """The contrasting negative path: a rejected submission must never
    result in a wallet reward, a referral qualification, or (since no
    reward means no funds) any possible withdrawal.
    """
    mock_bundle = _no_real_email_delivery
    client = APIClient()
    access, _ = _register_and_verify(client, "solo@example.com", mock_bundle, full_name="Solo Worker")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    admin = make_admin_user("admin2@example.com", role=AdminRole.ADMIN)
    admin_client = auth_client(APIClient(), admin)
    task_response = admin_client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "Some task",
            "description": "d",
            "category": TaskCategory.OTHER,
            "reward_amount": "20.00",
            "status": "ACTIVE",
        },
        format="json",
    )
    task_id = task_response.data["id"]

    start_response = client.post(f"/api/v1/tasks/{task_id}/start/")
    submission_id = start_response.data["id"]
    client.post(f"/api/v1/submissions/{submission_id}/submit-proof/", {"proof_text": "done"}, format="json")

    moderator = make_admin_user("moderator2@example.com", role=AdminRole.MODERATOR)
    moderator_client = auth_client(APIClient(), moderator)
    reject_response = moderator_client.post(
        f"/api/v1/admin/submissions/{submission_id}/reject/", {"reason": "Screenshot didn't match"}, format="json"
    )
    assert reject_response.status_code == 200
    assert reject_response.data["status"] == SubmissionStatus.REJECTED

    worker = User.objects.get(email="solo@example.com")
    assert WalletService.get_or_create_wallet(worker).balance == Decimal("0.00")

    withdrawal_attempt = client.post(
        "/api/v1/withdrawals/request/",
        {"amount": "10.00", "destination_type": "PAYPAL", "destination_details": {"paypal_email": "x@example.com"}},
        format="json",
    )
    assert withdrawal_attempt.status_code == 400
    assert withdrawal_attempt.data["error"]["code"] == "insufficient_balance"
