from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole
from apps.referrals.exceptions import ReferralAlreadyRewardedError, SelfReferralError
from apps.referrals.models import Referral, ReferralStatus
from apps.referrals.services import ReferralService
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus
from apps.wallet.models import TransactionType, WalletTransaction
from apps.wallet.services import WalletService


def _make_task(**overrides):
    defaults = dict(
        title="Some task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("1.00"),
        status=TaskStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_approving_eligible_task_qualifies_and_pays_referral_reward():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)

    task = _make_task()
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    referral = Referral.objects.get(referred_user=referred)
    assert referral.status == ReferralStatus.REWARDED
    assert referral.qualifying_submission_id == submission.id
    assert referral.qualified_at is not None and referral.rewarded_at is not None

    referrer_wallet = WalletService.get_or_create_wallet(referrer)
    assert referrer_wallet.balance == Decimal("0.50")

    txn = WalletTransaction.objects.get(wallet=referrer_wallet)
    assert txn.transaction_type == TransactionType.REFERRAL_REWARD
    assert txn.amount == Decimal("0.50")
    assert txn.idempotency_key == f"referral_reward:{referral.id}"


@pytest.mark.django_db
def test_task_marked_ineligible_does_not_qualify_referral():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)

    task = _make_task(counts_toward_referral=False)
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    referral = Referral.objects.get(referred_user=referred)
    assert referral.status == ReferralStatus.PENDING
    assert WalletService.get_or_create_wallet(referrer).balance == Decimal("0.00")


@pytest.mark.django_db
def test_second_approved_task_does_not_pay_referral_reward_twice():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)
    admin = make_admin_user()

    first_task = _make_task(title="First task")
    second_task = _make_task(title="Second task")

    for task in (first_task, second_task):
        submission = SubmissionService.start_task(user=referred, task_id=task.id)
        SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
        SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    referrer_wallet = WalletService.get_or_create_wallet(referrer)
    assert referrer_wallet.balance == Decimal("0.50")
    assert WalletTransaction.objects.filter(
        wallet=referrer_wallet, transaction_type=TransactionType.REFERRAL_REWARD
    ).count() == 1


@pytest.mark.django_db
def test_rejected_submission_does_not_qualify_referral():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)

    task = _make_task()
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.reject(submission_id=submission.id, admin_user=admin, reason="invalid")

    referral = Referral.objects.get(referred_user=referred)
    assert referral.status == ReferralStatus.PENDING
    assert WalletService.get_or_create_wallet(referrer).balance == Decimal("0.00")


@pytest.mark.django_db
def test_user_without_a_referrer_does_not_error_on_approval():
    """A user who registered without a referral code has no Referral row
    at all — approving their submissions must be a normal no-op for the
    referral receiver, not an error.
    """
    user = make_active_user("solo@example.com")
    task = _make_task()
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    approved = SubmissionService.approve(submission_id=submission.id, admin_user=admin)
    assert approved.status == "APPROVED"
    assert Referral.objects.count() == 0


@pytest.mark.django_db
def test_self_referral_is_rejected_at_service_layer():
    user = make_active_user("solo@example.com")
    with pytest.raises(SelfReferralError):
        ReferralService.create_referral(referrer=user, referred_user=user)


@pytest.mark.django_db
def test_admin_can_block_a_pending_referral():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    referral = Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)
    admin = make_admin_user(role=AdminRole.MODERATOR)

    client = auth_client(APIClient(), admin)
    response = client.post(
        f"/api/v1/admin/referrals/{referral.id}/block/", {"reason": "Suspected fake account"}, format="json"
    )
    assert response.status_code == 200
    referral.refresh_from_db()
    assert referral.status == ReferralStatus.BLOCKED
    assert referral.blocked_reason == "Suspected fake account"


@pytest.mark.django_db
def test_blocked_referral_never_qualifies_even_with_an_eligible_task():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    referral = Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)
    admin = make_admin_user()
    ReferralService.block(referral_id=referral.id, admin_user=admin, reason="fraud")

    task = _make_task()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    referral.refresh_from_db()
    assert referral.status == ReferralStatus.BLOCKED
    assert WalletService.get_or_create_wallet(referrer).balance == Decimal("0.00")


@pytest.mark.django_db
def test_cannot_block_an_already_rewarded_referral():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    referral = Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)
    admin = make_admin_user()

    task = _make_task()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    with pytest.raises(ReferralAlreadyRewardedError):
        ReferralService.block(referral_id=referral.id, admin_user=admin, reason="too late")


@pytest.mark.django_db
def test_referral_summary_endpoint():
    referrer = make_active_user("referrer@example.com")
    referred = make_active_user("referred@example.com", referred_by=referrer)
    Referral.objects.create(referrer=referrer, referred_user=referred, status=ReferralStatus.PENDING)
    admin = make_admin_user()

    task = _make_task()
    submission = SubmissionService.start_task(user=referred, task_id=task.id)
    SubmissionService.submit_proof(user=referred, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    client = auth_client(APIClient(), referrer)
    response = client.get("/api/v1/referrals/summary/")
    assert response.status_code == 200
    assert response.data["total_referred"] == 1
    assert response.data["total_rewarded"] == 1
    assert response.data["total_earned"] == "0.50"
    assert response.data["referral_code"] == referrer.referral_code
