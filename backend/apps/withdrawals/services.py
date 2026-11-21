import logging
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.payments.models import PaymentTransactionStatus
from apps.payments.services import PaymentService
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService

from .exceptions import (
    BelowMinimumWithdrawalError,
    WithdrawalNotApprovedError,
    WithdrawalNotCancellableError,
    WithdrawalNotFoundError,
    WithdrawalNotPendingError,
    WithdrawalNotRejectableError,
)
from .models import Withdrawal, WithdrawalStatus
from .signals import withdrawal_approved, withdrawal_rejected, withdrawal_requested

logger = logging.getLogger("guaranty")


class WithdrawalService:
    """Implements the blueprint's workflow exactly:

        REQUEST → VALIDATE → CHECK BALANCE → RESERVE FUNDS → ADMIN REVIEW
        → APPROVE/REJECT → PROCESSING → PROVIDER CONFIRMATION → PAID

    "Check available balance" + "Reserve funds" are the same step here: the
    reservation *is* an immediate ledger debit (a WITHDRAWAL transaction)
    at request time, made through WalletService, which already refuses to
    let a balance go negative. If it would, InsufficientBalanceError rolls
    back the whole request — there's never a PENDING withdrawal sitting
    around without funds actually reserved behind it.

    A withdrawal is only ever marked PAID by `confirm_paid`, which is only
    ever called after the payment adapter reports success (synchronously
    in `process`, or asynchronously via `PaymentService.handle_webhook`) —
    never merely because a payment attempt was *initiated*.
    """

    @classmethod
    @transaction.atomic
    def request_withdrawal(
        cls, *, user, amount: Decimal, destination_type: str, destination_details: dict
    ) -> Withdrawal:
        amount = Decimal(amount)
        minimum = Decimal(settings.WITHDRAWAL_MINIMUM_AMOUNT)
        if amount < minimum:
            raise BelowMinimumWithdrawalError(message=f"The minimum withdrawal amount is ${minimum}.")

        PaymentService.validate_destination(destination_type, destination_details)

        withdrawal = Withdrawal.objects.create(
            user=user,
            amount=amount,
            destination_type=destination_type,
            destination_details=destination_details,
            status=WithdrawalStatus.PENDING,
        )

        WalletService.record_transaction(
            user=user,
            transaction_type=TransactionType.WITHDRAWAL,
            amount=-amount,
            idempotency_key=f"withdrawal_reserve:{withdrawal.id}",
            description=f"Withdrawal request #{withdrawal.id}",
            withdrawal=withdrawal,
        )
        logger.info(
            "Withdrawal requested [withdrawal_id=%s, user_id=%s, amount=%s]", withdrawal.id, user.id, amount
        )
        withdrawal_requested.send(sender=cls, withdrawal=withdrawal)
        return withdrawal

    @staticmethod
    def _get_locked(withdrawal_id) -> Withdrawal:
        try:
            return Withdrawal.objects.select_for_update().get(id=withdrawal_id)
        except Withdrawal.DoesNotExist:
            raise WithdrawalNotFoundError()

    @classmethod
    @transaction.atomic
    def cancel(cls, *, withdrawal_id, user) -> Withdrawal:
        """User-initiated cancellation of their own withdrawal — only
        while still PENDING. Once an admin has approved (or rejected) it,
        only an admin can act on it further.
        """
        try:
            withdrawal = Withdrawal.objects.select_for_update().get(id=withdrawal_id, user=user)
        except Withdrawal.DoesNotExist:
            raise WithdrawalNotFoundError()

        if withdrawal.status != WithdrawalStatus.PENDING:
            raise WithdrawalNotCancellableError()

        withdrawal.status = WithdrawalStatus.CANCELLED
        withdrawal.save(update_fields=["status"])

        WalletService.record_transaction(
            user=user,
            transaction_type=TransactionType.WITHDRAWAL_REVERSAL,
            amount=withdrawal.amount,
            idempotency_key=f"withdrawal_reversal:{withdrawal.id}",
            description=f"Reversal for cancelled withdrawal #{withdrawal.id}",
            withdrawal=withdrawal,
        )
        logger.info("Withdrawal cancelled by user [withdrawal_id=%s]", withdrawal.id)
        return withdrawal

    @classmethod
    @transaction.atomic
    def approve(cls, *, withdrawal_id, admin_user) -> Withdrawal:
        withdrawal = cls._get_locked(withdrawal_id)
        if withdrawal.status != WithdrawalStatus.PENDING:
            raise WithdrawalNotPendingError()

        withdrawal.status = WithdrawalStatus.APPROVED
        withdrawal.reviewed_by = admin_user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        logger.info("Withdrawal approved [withdrawal_id=%s, admin_id=%s]", withdrawal.id, admin_user.id)
        withdrawal_approved.send(sender=cls, withdrawal=withdrawal)
        return withdrawal

    @classmethod
    @transaction.atomic
    def reject(cls, *, withdrawal_id, admin_user, reason: str) -> Withdrawal:
        withdrawal = cls._get_locked(withdrawal_id)
        if withdrawal.status not in (WithdrawalStatus.PENDING, WithdrawalStatus.APPROVED):
            raise WithdrawalNotRejectableError()

        withdrawal.status = WithdrawalStatus.REJECTED
        withdrawal.reviewed_by = admin_user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.rejection_reason = reason
        withdrawal.save(update_fields=["status", "reviewed_by", "reviewed_at", "rejection_reason"])

        WalletService.record_transaction(
            user=withdrawal.user,
            transaction_type=TransactionType.WITHDRAWAL_REVERSAL,
            amount=withdrawal.amount,
            idempotency_key=f"withdrawal_reversal:{withdrawal.id}",
            description=f"Reversal for rejected withdrawal #{withdrawal.id}",
            withdrawal=withdrawal,
        )
        logger.info("Withdrawal rejected [withdrawal_id=%s, admin_id=%s]", withdrawal.id, admin_user.id)
        withdrawal_rejected.send(sender=cls, withdrawal=withdrawal)
        return withdrawal

    @classmethod
    @transaction.atomic
    def process(cls, *, withdrawal_id, admin_user) -> Withdrawal:
        """Moves an APPROVED withdrawal to PROCESSING and attempts payment.
        Terminal state depends entirely on what the adapter reports:
        synchronous success → PAID (via confirm_paid); synchronous failure
        → back to APPROVED so an admin can retry or reject; still-pending
        (async providers) → stays PROCESSING until a webhook arrives.
        """
        withdrawal = cls._get_locked(withdrawal_id)
        if withdrawal.status != WithdrawalStatus.APPROVED:
            raise WithdrawalNotApprovedError()

        withdrawal.status = WithdrawalStatus.PROCESSING
        withdrawal.save(update_fields=["status"])
        logger.info("Withdrawal processing started [withdrawal_id=%s, admin_id=%s]", withdrawal.id, admin_user.id)

        payment_txn = PaymentService.process_payment(withdrawal)

        if payment_txn.status == PaymentTransactionStatus.SUCCEEDED:
            withdrawal = cls.confirm_paid(
                withdrawal_id=withdrawal.id, provider_transaction_id=payment_txn.provider_transaction_id
            )
        elif payment_txn.status == PaymentTransactionStatus.FAILED:
            withdrawal = cls.confirm_failed(withdrawal_id=withdrawal.id, reason=payment_txn.error_message)
        # else: still INITIATED — a real async provider hasn't confirmed
        # yet; withdrawal stays PROCESSING until PaymentService.handle_webhook
        # calls confirm_paid/confirm_failed later.

        return withdrawal

    @classmethod
    @transaction.atomic
    def confirm_paid(cls, *, withdrawal_id, provider_transaction_id: str) -> Withdrawal:
        """The *only* place a withdrawal is marked PAID — called either
        synchronously from `process` (dev adapter, or any provider that
        confirms immediately) or asynchronously from
        `PaymentService.handle_webhook` (real async providers). Either way,
        this only ever runs after the adapter has actually reported
        success — never merely because a payment attempt was sent.
        """
        withdrawal = cls._get_locked(withdrawal_id)
        if withdrawal.status == WithdrawalStatus.PAID:
            return withdrawal  # already confirmed — webhook redelivery, safe no-op
        if withdrawal.status != WithdrawalStatus.PROCESSING:
            # Defensive: shouldn't happen given the state machine above,
            # but refuse rather than silently mark something PAID from an
            # unexpected state.
            raise WithdrawalNotApprovedError(
                message="Cannot confirm payment for a withdrawal that isn't currently processing."
            )

        withdrawal.status = WithdrawalStatus.PAID
        withdrawal.provider_transaction_id = provider_transaction_id
        withdrawal.paid_at = timezone.now()
        withdrawal.save(update_fields=["status", "provider_transaction_id", "paid_at"])
        logger.info(
            "Withdrawal paid [withdrawal_id=%s, provider_transaction_id=%s]",
            withdrawal.id,
            provider_transaction_id,
        )
        return withdrawal

    @classmethod
    @transaction.atomic
    def confirm_failed(cls, *, withdrawal_id, reason: str) -> Withdrawal:
        """Reverts a failed payment attempt back to APPROVED (retryable)
        rather than automatically rejecting — a transient provider error
        shouldn't force a full reversal + user re-request; an admin can
        just hit "process" again, or explicitly reject if the failure
        looks permanent.
        """
        withdrawal = cls._get_locked(withdrawal_id)
        if withdrawal.status != WithdrawalStatus.PROCESSING:
            return withdrawal  # already resolved one way or another — no-op

        withdrawal.status = WithdrawalStatus.APPROVED
        withdrawal.save(update_fields=["status"])
        logger.warning("Withdrawal payment failed [withdrawal_id=%s]: %s", withdrawal.id, reason)
        return withdrawal
