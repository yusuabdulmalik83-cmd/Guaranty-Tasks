import logging

from django.conf import settings
from django.db import transaction

from .adapters import PaymentAdapterError, WebhookVerificationError, get_payment_adapter
from .exceptions import PaymentProcessingError, WebhookProcessingError
from .models import PaymentTransaction, PaymentTransactionStatus

logger = logging.getLogger("guaranty")


class PaymentService:
    """
    PaymentService
    ├── validate_destination()
    ├── create_withdrawal()
    ├── process_payment()
    ├── check_payment_status()
    └── handle_webhook()

    Everything here delegates to whatever adapter `get_payment_adapter()`
    returns — this class never imports a specific provider's SDK, and
    never talks to withdrawals/wallet models beyond the `Withdrawal`
    object it's handed and the `PaymentTransaction` audit rows it owns.
    """

    @staticmethod
    def validate_destination(destination_type: str, details: dict) -> None:
        adapter = get_payment_adapter()
        try:
            adapter.validate_destination(destination_type, details)
        except PaymentAdapterError as exc:
            raise PaymentProcessingError(message=str(exc))

    @staticmethod
    def create_withdrawal(withdrawal) -> PaymentTransaction:
        """Records the *intent* to pay — an INITIATED PaymentTransaction —
        before any money moves. Idempotent per withdrawal: calling this
        again for the same withdrawal returns the existing row (whatever
        state it's in) instead of creating a second attempt record.
        """
        existing = (
            PaymentTransaction.objects.filter(withdrawal=withdrawal).order_by("-created_at").first()
        )
        if existing is not None:
            return existing
        return PaymentTransaction.objects.create(
            withdrawal=withdrawal,
            provider=settings.PAYMENT_PROVIDER,
            status=PaymentTransactionStatus.INITIATED,
        )

    @classmethod
    @transaction.atomic
    def process_payment(cls, withdrawal) -> PaymentTransaction:
        payment_txn = cls.create_withdrawal(withdrawal)
        if payment_txn.status != PaymentTransactionStatus.INITIATED:
            # Already resolved (succeeded or failed) — never silently
            # re-attempt a payout that's already been decided.
            return payment_txn

        adapter = get_payment_adapter()
        try:
            result = adapter.process_payment(withdrawal)
        except PaymentAdapterError as exc:
            # Secure error handling: log the real provider error server-side,
            # never pass raw provider error text back to the client.
            logger.error("Payment adapter error [withdrawal_id=%s]: %s", withdrawal.id, exc)
            payment_txn.status = PaymentTransactionStatus.FAILED
            payment_txn.error_message = "Payment provider error. See server logs for details."
            payment_txn.save(update_fields=["status", "error_message"])
            return payment_txn

        if result["success"]:
            payment_txn.status = PaymentTransactionStatus.SUCCEEDED
            payment_txn.provider_transaction_id = result["provider_transaction_id"] or ""
        elif result.get("error"):
            payment_txn.status = PaymentTransactionStatus.FAILED
            payment_txn.error_message = result["error"]
        else:
            # Still pending (async provider) — but many providers hand back
            # a reference id immediately even before confirming success, so
            # store it now if given: the eventual webhook needs it to find
            # this row. Status stays INITIATED either way.
            if result.get("provider_transaction_id"):
                payment_txn.provider_transaction_id = result["provider_transaction_id"]

        payment_txn.save(update_fields=["status", "provider_transaction_id", "error_message"])
        return payment_txn

    @staticmethod
    def check_payment_status(provider_transaction_id: str) -> dict:
        adapter = get_payment_adapter()
        return adapter.check_payment_status(provider_transaction_id)

    @classmethod
    @transaction.atomic
    def handle_webhook(cls, *, payload: bytes, signature: str) -> PaymentTransaction:
        adapter = get_payment_adapter()
        try:
            event = adapter.verify_webhook(payload, signature)
        except WebhookVerificationError as exc:
            logger.warning("Webhook signature verification failed: %s", exc)
            raise WebhookProcessingError()

        provider_transaction_id = event.get("provider_transaction_id")
        if not provider_transaction_id:
            raise WebhookProcessingError(message="Webhook payload missing provider_transaction_id.")

        try:
            payment_txn = PaymentTransaction.objects.select_for_update().get(
                provider_transaction_id=provider_transaction_id
            )
        except PaymentTransaction.DoesNotExist:
            raise WebhookProcessingError(message="Unknown provider_transaction_id.")

        if payment_txn.status in (PaymentTransactionStatus.SUCCEEDED, PaymentTransactionStatus.FAILED):
            # Already finalized — webhooks can and do arrive more than
            # once for the same event, so redelivery must be a safe no-op.
            return payment_txn

        # Local import: payments must not have a module-level dependency on
        # withdrawals (withdrawals already imports payments at module
        # level for process_payment/validate_destination — a module-level
        # import back the other way would be circular). This keeps the
        # dependency one-directional everywhere except this one call site.
        from apps.withdrawals.services import WithdrawalService

        if event["status"] == "paid":
            payment_txn.status = PaymentTransactionStatus.SUCCEEDED
            payment_txn.save(update_fields=["status"])
            WithdrawalService.confirm_paid(
                withdrawal_id=payment_txn.withdrawal_id, provider_transaction_id=provider_transaction_id
            )
        else:
            payment_txn.status = PaymentTransactionStatus.FAILED
            payment_txn.error_message = str(event.get("raw", {}).get("error", ""))[:500]
            payment_txn.save(update_fields=["status", "error_message"])
            WithdrawalService.confirm_failed(
                withdrawal_id=payment_txn.withdrawal_id, reason="Provider reported failure via webhook."
            )

        return payment_txn
