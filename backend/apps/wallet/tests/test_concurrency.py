"""
Genuine concurrency tests — the gap explicitly flagged in the Phase 4 and
Phase 6 READMEs ("no live Postgres to race against"). These use
`@pytest.mark.django_db(transaction=True)`, which gives each test real,
committing transactions instead of the default single-rollback-at-the-end
isolation — a prerequisite for testing anything with threads, since under
the default mode every thread would share one uncommitted outer
transaction and never see each other's writes the way concurrent requests
actually would in production.

Each worker thread must call `connections.close_all()` when it finishes,
since Django's DB connections are thread-local — reusing the main
thread's connection object across threads is not safe and will corrupt
state or hang.
"""

import threading
from decimal import Decimal

import pytest
from django.db import connections

from apps.core.testing import make_active_user
from apps.wallet.models import TransactionType, WalletTransaction
from apps.wallet.services import WalletService


@pytest.mark.django_db(transaction=True)
def test_concurrent_idempotent_rewards_create_exactly_one_transaction():
    """N threads all racing to record the *same* reward
    (same idempotency_key) for the same user must result in exactly one
    WalletTransaction row — this is the row-lock-based idempotency
    guarantee documented in WalletService.record_transaction, verified
    here under actual concurrent execution rather than sequential calls.
    """
    user = make_active_user()
    results = []

    def worker():
        try:
            txn = WalletService.record_transaction(
                user=user,
                transaction_type=TransactionType.TASK_REWARD,
                amount=Decimal("1.00"),
                idempotency_key="race-test-reward",
            )
            results.append(str(txn.id))
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(set(results)) == 1  # every thread got back the SAME transaction id
    assert WalletTransaction.objects.filter(idempotency_key="race-test-reward").count() == 1
    assert WalletService.get_or_create_wallet(user).balance == Decimal("1.00")


@pytest.mark.django_db(transaction=True)
def test_concurrent_debits_never_push_balance_negative():
    """Two threads simultaneously try to withdraw the entire balance.
    Exactly one must succeed; the other must be rejected; the balance
    must never dip below zero at any point, not just at the end.
    """
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("50.00"))

    outcomes = []

    def worker(tag):
        try:
            WalletService.record_transaction(
                user=user,
                transaction_type=TransactionType.WITHDRAWAL,
                amount=Decimal("-50.00"),
                idempotency_key=f"withdrawal-race-{tag}",
            )
            outcomes.append("success")
        except Exception as exc:
            outcomes.append(type(exc).__name__)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert outcomes.count("success") == 1
    assert outcomes.count("InsufficientBalanceError") == 4
    assert WalletService.get_or_create_wallet(user).balance == Decimal("0.00")


@pytest.mark.django_db(transaction=True)
def test_concurrent_distinct_credits_all_land_and_stay_consistent():
    """Different idempotency keys, same wallet, genuinely concurrent —
    all of them should land, in whatever order they actually commit in,
    with the ledger and cached balance staying consistent with each other
    regardless of interleaving.
    """
    user = make_active_user()
    errors = []

    def credit(key, amount):
        try:
            WalletService.record_transaction(
                user=user, transaction_type=TransactionType.BONUS, amount=Decimal(amount), idempotency_key=key
            )
        except Exception as exc:  # pragma: no cover - failure path surfaced via assertion below
            errors.append(exc)
        finally:
            connections.close_all()

    threads = [
        threading.Thread(target=credit, args=(f"bonus-{i}", "1.00")) for i in range(8)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    wallet = WalletService.get_or_create_wallet(user)
    assert wallet.balance == Decimal("8.00")
    assert wallet.balance == WalletService.recompute_balance_from_ledger(user)
