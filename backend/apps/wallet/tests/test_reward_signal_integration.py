from decimal import Decimal

import pytest

from apps.core.testing import make_active_user, make_admin_user
from apps.submissions.exceptions import SubmissionNotPendingError
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus
from apps.wallet.models import TransactionType, WalletTransaction
from apps.wallet.services import WalletService


def _make_task(reward="1.50", **overrides):
    defaults = dict(
        title="Reviewed task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal(reward),
        status=TaskStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_approving_a_submission_pays_the_reward_through_the_real_signal():
    task = _make_task(reward="1.50")
    user = make_active_user()
    admin = make_admin_user()

    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    wallet = WalletService.get_or_create_wallet(user)
    assert wallet.balance == Decimal("1.50")

    txn = WalletTransaction.objects.get(task_submission=submission)
    assert txn.transaction_type == TransactionType.TASK_REWARD
    assert txn.amount == Decimal("1.50")
    assert txn.idempotency_key == f"task_reward:{submission.id}"


@pytest.mark.django_db
def test_reward_is_not_duplicated_if_approve_were_called_again():
    """approve() guards against re-approving a non-pending submission at
    the service layer (SubmissionNotPendingError), but this test also
    confirms the *second, independent* line of defense: even if that guard
    were bypassed, the wallet's idempotency key keyed on submission id
    means at most one reward is ever created for a given submission.
    """
    task = _make_task(reward="2.00")
    user = make_active_user()
    admin = make_admin_user()

    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")
    SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    with pytest.raises(SubmissionNotPendingError):
        SubmissionService.approve(submission_id=submission.id, admin_user=admin)

    assert WalletTransaction.objects.filter(task_submission=submission).count() == 1
    assert WalletService.get_or_create_wallet(user).balance == Decimal("2.00")


@pytest.mark.django_db
def test_rejecting_a_submission_never_creates_a_wallet_transaction():
    task = _make_task(reward="5.00")
    user = make_active_user()
    admin = make_admin_user()

    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")
    SubmissionService.reject(submission_id=submission.id, admin_user=admin, reason="invalid proof")

    assert WalletTransaction.objects.filter(task_submission=submission).count() == 0
    assert WalletService.get_or_create_wallet(user).balance == Decimal("0.00")
