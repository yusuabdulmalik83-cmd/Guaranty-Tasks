from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.exceptions import BelowMinimumWithdrawalError
from apps.withdrawals.models import Withdrawal, WithdrawalStatus
from apps.withdrawals.services import WithdrawalService

PAYPAL_DESTINATION = {"paypal_email": "user@paypal.example"}


def _fund(user, amount: str):
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal(amount))


@pytest.mark.django_db
def test_request_below_minimum_is_rejected():
    user = make_active_user()
    _fund(user, "100.00")
    with pytest.raises(BelowMinimumWithdrawalError):
        WithdrawalService.request_withdrawal(
            user=user, amount=Decimal("5.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
        )
    assert WalletService.get_or_create_wallet(user).balance == Decimal("100.00")


@pytest.mark.django_db
def test_request_with_invalid_destination_is_rejected():
    user = make_active_user()
    _fund(user, "100.00")
    response = auth_client(APIClient(), user).post(
        "/api/v1/withdrawals/request/",
        {"amount": "20.00", "destination_type": "PAYPAL", "destination_details": {}},
        format="json",
    )
    assert response.status_code == 400
    assert Withdrawal.objects.count() == 0


@pytest.mark.django_db
def test_valid_request_reserves_funds_immediately():
    user = make_active_user()
    _fund(user, "100.00")

    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
    )

    assert withdrawal.status == WithdrawalStatus.PENDING
    wallet = WalletService.get_or_create_wallet(user)
    assert wallet.balance == Decimal("80.00")

    txn = wallet.transactions.get(withdrawal=withdrawal)
    assert txn.transaction_type == TransactionType.WITHDRAWAL
    assert txn.amount == Decimal("-20.00")


@pytest.mark.django_db
def test_insufficient_balance_leaves_no_orphan_withdrawal():
    user = make_active_user()
    _fund(user, "15.00")

    from apps.wallet.exceptions import InsufficientBalanceError

    with pytest.raises(InsufficientBalanceError):
        WithdrawalService.request_withdrawal(
            user=user, amount=Decimal("50.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
        )

    # The whole request rolled back — no half-created withdrawal record.
    assert Withdrawal.objects.count() == 0
    assert WalletService.get_or_create_wallet(user).balance == Decimal("15.00")


@pytest.mark.django_db
def test_request_via_api_returns_201_and_serialized_withdrawal():
    user = make_active_user()
    _fund(user, "100.00")
    client = auth_client(APIClient(), user)

    response = client.post(
        "/api/v1/withdrawals/request/",
        {"amount": "20.00", "destination_type": "PAYPAL", "destination_details": PAYPAL_DESTINATION},
        format="json",
    )
    assert response.status_code == 201
    assert response.data["status"] == WithdrawalStatus.PENDING
    assert response.data["amount"] == "20.00"
