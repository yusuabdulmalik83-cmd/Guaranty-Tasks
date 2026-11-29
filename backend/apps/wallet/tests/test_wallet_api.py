from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole
from apps.wallet.models import TransactionType, WalletTransaction
from apps.wallet.services import WalletService


@pytest.mark.django_db
def test_wallet_summary_requires_authentication():
    response = APIClient().get("/api/v1/wallet/")
    assert response.status_code == 401


@pytest.mark.django_db
def test_wallet_summary_endpoint_returns_balance():
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("4.25"))

    client = auth_client(APIClient(), user)
    response = client.get("/api/v1/wallet/")
    assert response.status_code == 200
    assert response.data["balance"] == "4.25"


@pytest.mark.django_db
def test_wallet_transactions_are_scoped_to_the_requesting_user():
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    WalletService.record_transaction(user=owner, transaction_type=TransactionType.BONUS, amount=Decimal("1.00"))
    WalletService.record_transaction(user=other, transaction_type=TransactionType.BONUS, amount=Decimal("9.00"))

    client = auth_client(APIClient(), owner)
    response = client.get("/api/v1/wallet/transactions/")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["amount"] == "1.00"


@pytest.mark.django_db
def test_non_admin_cannot_adjust_balances():
    target = make_active_user("target@example.com")
    client = auth_client(APIClient(), make_active_user("attacker@example.com"))
    response = client.post(
        "/api/v1/admin/wallet/adjust/",
        {"user_id": str(target.id), "amount": "50.00", "reason": "free money"},
        format="json",
    )
    assert response.status_code == 403
    assert WalletService.get_or_create_wallet(target).balance == Decimal("0.00")


@pytest.mark.django_db
def test_admin_can_adjust_balance_and_it_is_ledgered():
    target = make_active_user("target@example.com")
    admin = make_admin_user(role=AdminRole.FINANCE)
    client = auth_client(APIClient(), admin)

    response = client.post(
        "/api/v1/admin/wallet/adjust/",
        {"user_id": str(target.id), "amount": "5.00", "reason": "goodwill credit"},
        format="json",
    )
    assert response.status_code == 201
    assert WalletService.get_or_create_wallet(target).balance == Decimal("5.00")

    txn = WalletTransaction.objects.get(wallet__user=target)
    assert txn.transaction_type == TransactionType.ADMIN_ADJUSTMENT
    assert txn.created_by_id == admin.id
    assert txn.description == "goodwill credit"


@pytest.mark.django_db
def test_admin_adjustment_cannot_push_balance_negative():
    target = make_active_user("target@example.com")
    admin = make_admin_user(role=AdminRole.FINANCE)
    client = auth_client(APIClient(), admin)

    response = client.post(
        "/api/v1/admin/wallet/adjust/",
        {"user_id": str(target.id), "amount": "-10.00", "reason": "correction"},
        format="json",
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "insufficient_balance"


@pytest.mark.django_db
def test_admin_adjustment_rejects_zero_amount():
    target = make_active_user("target@example.com")
    admin = make_admin_user(role=AdminRole.FINANCE)
    client = auth_client(APIClient(), admin)

    response = client.post(
        "/api/v1/admin/wallet/adjust/",
        {"user_id": str(target.id), "amount": "0.00", "reason": "noop"},
        format="json",
    )
    assert response.status_code == 400
