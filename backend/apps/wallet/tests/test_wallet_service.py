from decimal import Decimal

import pytest

from apps.core.testing import make_active_user
from apps.wallet.exceptions import InsufficientBalanceError
from apps.wallet.models import TransactionType, WalletTransaction
from apps.wallet.services import WalletService


@pytest.mark.django_db
def test_record_transaction_credits_balance():
    user = make_active_user()
    txn = WalletService.record_transaction(
        user=user, transaction_type=TransactionType.BONUS, amount=Decimal("2.50"), description="Welcome bonus"
    )
    assert txn.balance_after == Decimal("2.50")
    assert WalletService.get_or_create_wallet(user).balance == Decimal("2.50")


@pytest.mark.django_db
def test_record_transaction_debits_balance():
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("10.00"))
    txn = WalletService.record_transaction(
        user=user, transaction_type=TransactionType.WITHDRAWAL, amount=Decimal("-4.00")
    )
    assert txn.balance_after == Decimal("6.00")
    assert WalletService.get_or_create_wallet(user).balance == Decimal("6.00")


@pytest.mark.django_db
def test_negative_balance_is_rejected():
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("5.00"))

    with pytest.raises(InsufficientBalanceError):
        WalletService.record_transaction(
            user=user, transaction_type=TransactionType.WITHDRAWAL, amount=Decimal("-10.00")
        )

    # The rejected debit must not have partially applied.
    assert WalletService.get_or_create_wallet(user).balance == Decimal("5.00")


@pytest.mark.django_db
def test_decimal_precision_is_exact_across_many_small_transactions():
    """Ten 0.10 credits should sum to exactly 1.00 — the classic case where
    float arithmetic (0.1 + 0.1 + ... ten times) drifts to 0.9999999999999999.
    """
    user = make_active_user()
    for _ in range(10):
        WalletService.record_transaction(
            user=user, transaction_type=TransactionType.TASK_REWARD, amount=Decimal("0.10")
        )
    assert WalletService.get_or_create_wallet(user).balance == Decimal("1.00")


@pytest.mark.django_db
def test_idempotency_key_prevents_duplicate_reward():
    user = make_active_user()
    first = WalletService.record_transaction(
        user=user,
        transaction_type=TransactionType.TASK_REWARD,
        amount=Decimal("1.00"),
        idempotency_key="task_reward:same-key",
    )
    second = WalletService.record_transaction(
        user=user,
        transaction_type=TransactionType.TASK_REWARD,
        amount=Decimal("1.00"),
        idempotency_key="task_reward:same-key",
    )
    assert first.id == second.id
    assert WalletTransaction.objects.filter(idempotency_key="task_reward:same-key").count() == 1
    assert WalletService.get_or_create_wallet(user).balance == Decimal("1.00")


@pytest.mark.django_db
def test_ledger_matches_cached_balance():
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("3.00"))
    WalletService.record_transaction(user=user, transaction_type=TransactionType.TASK_REWARD, amount=Decimal("1.50"))
    WalletService.record_transaction(user=user, transaction_type=TransactionType.WITHDRAWAL, amount=Decimal("-2.00"))

    wallet = WalletService.get_or_create_wallet(user)
    assert wallet.balance == WalletService.recompute_balance_from_ledger(user)


@pytest.mark.django_db
def test_wallet_transaction_is_immutable():
    user = make_active_user()
    txn = WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("1.00"))

    txn.description = "tampered"
    with pytest.raises(ValueError):
        txn.save()

    with pytest.raises(ValueError):
        txn.delete()


@pytest.mark.django_db
def test_wallet_summary_reflects_pending_and_earned():
    from apps.submissions.services import SubmissionService
    from apps.tasks.models import Task, TaskCategory, TaskStatus

    user = make_active_user()
    approved_task = Task.objects.create(
        title="Approved task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("2.00"),
        status=TaskStatus.ACTIVE,
    )
    pending_task = Task.objects.create(
        title="Pending task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("3.00"),
        status=TaskStatus.ACTIVE,
    )
    admin = make_active_user("admin@example.com")
    admin.admin_role = "ADMIN"
    admin.save(update_fields=["admin_role"])

    approved_submission = SubmissionService.start_task(user=user, task_id=approved_task.id)
    SubmissionService.submit_proof(user=user, submission_id=approved_submission.id, proof_text="done")
    SubmissionService.approve(submission_id=approved_submission.id, admin_user=admin)

    SubmissionService.start_task(user=user, task_id=pending_task.id)  # left STARTED, not submitted

    summary = WalletService.summary(user)
    assert summary["balance"] == Decimal("2.00")
    assert summary["total_earned"] == Decimal("2.00")
    assert summary["pending_rewards"] == Decimal("3.00")
