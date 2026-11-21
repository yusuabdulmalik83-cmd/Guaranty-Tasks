from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.payments.models import PaymentTransaction, PaymentTransactionStatus
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.exceptions import (
    WithdrawalNotApprovedError,
    WithdrawalNotCancellableError,
    WithdrawalNotPendingError,
)
from apps.withdrawals.models import WithdrawalStatus
from apps.withdrawals.services import WithdrawalService

PAYPAL_DESTINATION = {"paypal_email": "user@paypal.example"}


def _fund(user, amount: str):
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal(amount))


def _request(user, amount="20.00"):
    return WithdrawalService.request_withdrawal(
        user=user, amount=Decimal(amount), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
    )


@pytest.mark.django_db
def test_user_can_cancel_own_pending_withdrawal():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)

    cancelled = WithdrawalService.cancel(withdrawal_id=withdrawal.id, user=user)
    assert cancelled.status == WithdrawalStatus.CANCELLED
    assert WalletService.get_or_create_wallet(user).balance == Decimal("100.00")


@pytest.mark.django_db
def test_cannot_cancel_after_admin_approval():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)

    with pytest.raises(WithdrawalNotCancellableError):
        WithdrawalService.cancel(withdrawal_id=withdrawal.id, user=user)


@pytest.mark.django_db
def test_user_cannot_cancel_someone_elses_withdrawal():
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    _fund(owner, "100.00")
    withdrawal = _request(owner)

    from apps.withdrawals.exceptions import WithdrawalNotFoundError

    with pytest.raises(WithdrawalNotFoundError):
        WithdrawalService.cancel(withdrawal_id=withdrawal.id, user=other)


@pytest.mark.django_db
def test_admin_reject_reverses_the_reservation():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    admin = make_admin_user()

    rejected = WithdrawalService.reject(withdrawal_id=withdrawal.id, admin_user=admin, reason="Bad account details")
    assert rejected.status == WithdrawalStatus.REJECTED
    assert WalletService.get_or_create_wallet(user).balance == Decimal("100.00")

    reversal = WalletService.get_or_create_wallet(user).transactions.get(
        transaction_type=TransactionType.WITHDRAWAL_REVERSAL
    )
    assert reversal.amount == Decimal("20.00")
    assert reversal.idempotency_key == f"withdrawal_reversal:{withdrawal.id}"


@pytest.mark.django_db
def test_cannot_process_a_withdrawal_that_is_not_approved():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    admin = make_admin_user()

    with pytest.raises(WithdrawalNotApprovedError):
        WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)


@pytest.mark.django_db
def test_cannot_approve_twice():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)

    with pytest.raises(WithdrawalNotPendingError):
        WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)


@pytest.mark.django_db
def test_full_happy_path_through_the_real_development_adapter():
    """Exercises the whole workflow end-to-end with settings.PAYMENT_PROVIDER
    left at its default ('development') — no mocking of the payment layer.
    """
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user, amount="25.00")
    admin = make_admin_user()

    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)
    processed = WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)

    assert processed.status == WithdrawalStatus.PAID
    assert processed.provider_transaction_id.startswith("DEV-")
    assert processed.paid_at is not None

    payment_txn = PaymentTransaction.objects.get(withdrawal=withdrawal)
    assert payment_txn.status == PaymentTransactionStatus.SUCCEEDED
    assert payment_txn.provider == "development"

    # Balance was already debited at request time — processing/paying
    # doesn't touch the wallet again.
    assert WalletService.get_or_create_wallet(user).balance == Decimal("75.00")


@pytest.mark.django_db
def test_confirm_paid_is_idempotent_for_webhook_redelivery():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)
    processed = WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)

    # Simulate the provider redelivering the same "paid" webhook event.
    again = WithdrawalService.confirm_paid(
        withdrawal_id=withdrawal.id, provider_transaction_id=processed.provider_transaction_id
    )
    assert again.status == WithdrawalStatus.PAID
    assert again.paid_at == processed.paid_at


@pytest.mark.django_db
def test_non_admin_cannot_approve_or_process_withdrawals():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = _request(user)
    attacker = make_active_user("attacker@example.com")
    client = auth_client(APIClient(), attacker)

    approve_response = client.post(f"/api/v1/admin/withdrawals/{withdrawal.id}/approve/")
    assert approve_response.status_code == 403

    process_response = client.post(f"/api/v1/admin/withdrawals/{withdrawal.id}/process/")
    assert process_response.status_code == 403
