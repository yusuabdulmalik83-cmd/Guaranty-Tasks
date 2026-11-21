import json
from decimal import Decimal
from unittest.mock import patch

import pytest

from apps.core.testing import make_active_user, make_admin_user
from apps.payments.adapters import BasePaymentAdapter, PaymentAdapterError
from apps.payments.exceptions import WebhookProcessingError
from apps.payments.models import PaymentTransaction, PaymentTransactionStatus
from apps.payments.services import PaymentService
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.models import WithdrawalStatus
from apps.withdrawals.services import WithdrawalService

PAYPAL_DESTINATION = {"paypal_email": "user@paypal.example"}


def _fund(user, amount: str):
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal(amount))


class _AsyncPendingAdapter(BasePaymentAdapter):
    """Simulates a real async provider: process_payment reports pending
    (not yet successful), and confirmation arrives later via a webhook.
    """

    def validate_destination(self, destination_type, details):
        if destination_type != "PAYPAL" or not details.get("paypal_email"):
            raise PaymentAdapterError("invalid destination")

    def process_payment(self, withdrawal):
        return {"success": False, "provider_transaction_id": "EXT-REF-123", "error": None}

    def check_payment_status(self, provider_transaction_id):
        return {"status": "pending", "provider_transaction_id": provider_transaction_id}

    def verify_webhook(self, payload, signature):
        data = json.loads(payload)
        return {
            "provider_transaction_id": data["provider_transaction_id"],
            "status": data["status"],
            "raw": data,
        }


@pytest.mark.django_db
def test_async_provider_stays_processing_until_webhook_confirms():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
    )
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)

    with patch("apps.payments.services.get_payment_adapter", return_value=_AsyncPendingAdapter()):
        processed = WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)
        assert processed.status == WithdrawalStatus.PROCESSING

        payment_txn = PaymentTransaction.objects.get(withdrawal=withdrawal)
        assert payment_txn.status == PaymentTransactionStatus.INITIATED
        assert payment_txn.provider_transaction_id == "EXT-REF-123"

        # Provider confirms via webhook sometime later.
        payload = json.dumps({"provider_transaction_id": "EXT-REF-123", "status": "paid"}).encode()
        PaymentService.handle_webhook(payload=payload, signature="irrelevant-for-this-fake-adapter")

    withdrawal.refresh_from_db()
    assert withdrawal.status == WithdrawalStatus.PAID
    assert withdrawal.provider_transaction_id == "EXT-REF-123"


@pytest.mark.django_db
def test_webhook_failure_event_reverts_withdrawal_to_approved_for_retry():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
    )
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)

    with patch("apps.payments.services.get_payment_adapter", return_value=_AsyncPendingAdapter()):
        WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)

        payload = json.dumps({"provider_transaction_id": "EXT-REF-123", "status": "failed"}).encode()
        PaymentService.handle_webhook(payload=payload, signature="irrelevant")

    withdrawal.refresh_from_db()
    assert withdrawal.status == WithdrawalStatus.APPROVED  # retryable, not auto-rejected
    # Funds remain reserved (no reversal) — a retry can still succeed.
    assert WalletService.get_or_create_wallet(user).balance == Decimal("80.00")


@pytest.mark.django_db
def test_webhook_for_unknown_provider_transaction_id_is_rejected():
    payload = json.dumps({"provider_transaction_id": "does-not-exist", "status": "paid"}).encode()
    with pytest.raises(WebhookProcessingError):
        PaymentService.handle_webhook(payload=payload, signature="x")


@pytest.mark.django_db
def test_duplicate_webhook_delivery_is_a_safe_no_op():
    user = make_active_user()
    _fund(user, "100.00")
    withdrawal = WithdrawalService.request_withdrawal(
        user=user, amount=Decimal("20.00"), destination_type="PAYPAL", destination_details=PAYPAL_DESTINATION
    )
    admin = make_admin_user()
    WithdrawalService.approve(withdrawal_id=withdrawal.id, admin_user=admin)
    processed = WithdrawalService.process(withdrawal_id=withdrawal.id, admin_user=admin)

    payload = json.dumps(
        {"provider_transaction_id": processed.provider_transaction_id, "status": "paid"}
    ).encode()

    # First delivery already happened synchronously inside `process` (dev
    # adapter resolves immediately) — this simulates the provider also
    # sending a webhook for the same event, which must not error or
    # double-process anything.
    PaymentService.handle_webhook(payload=payload, signature="x")

    withdrawal.refresh_from_db()
    assert withdrawal.status == WithdrawalStatus.PAID
    assert PaymentTransaction.objects.filter(withdrawal=withdrawal).count() == 1


@pytest.mark.django_db
def test_development_adapter_rejects_incomplete_paypal_destination():
    from apps.payments.exceptions import PaymentProcessingError

    with pytest.raises(PaymentProcessingError):
        PaymentService.validate_destination("PAYPAL", {})


@pytest.mark.django_db
def test_development_adapter_rejects_unsupported_destination_type():
    from apps.payments.exceptions import PaymentProcessingError

    with pytest.raises(PaymentProcessingError):
        PaymentService.validate_destination("CRYPTO_WALLET", {"address": "0x123"})
