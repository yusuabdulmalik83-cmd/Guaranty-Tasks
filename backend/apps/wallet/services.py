import logging
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from .exceptions import InsufficientBalanceError
from .models import TransactionType, Wallet, WalletTransaction
from .signals import transaction_recorded

logger = logging.getLogger("guaranty")


class WalletService:
    """The wallet is controlled entirely by the backend — this is the only
    place balance math happens. Nothing else (not a view, not another
    app's service, not the frontend) should ever set `Wallet.balance`
    directly; everything goes through `record_transaction`, which is the
    single choke point that (a) locks the wallet row, (b) checks the
    idempotency key, (c) refuses to go negative, and (d) writes an
    immutable ledger row before updating the cached balance — all inside
    one atomic transaction.
    """

    @staticmethod
    def get_or_create_wallet(user) -> Wallet:
        wallet, _ = Wallet.objects.get_or_create(user=user)
        return wallet

    @classmethod
    def _lock_wallet(cls, user) -> Wallet:
        # get_or_create first (cheap, and Django already handles the
        # create-race safely via the OneToOne unique constraint + retry),
        # then re-fetch under SELECT ... FOR UPDATE so the row is locked
        # for the remainder of this atomic block.
        cls.get_or_create_wallet(user)
        return Wallet.objects.select_for_update().get(user=user)

    @classmethod
    @transaction.atomic
    def record_transaction(
        cls,
        *,
        user,
        transaction_type: str,
        amount: Decimal,
        idempotency_key: str | None = None,
        description: str = "",
        task_submission=None,
        withdrawal=None,
        created_by=None,
    ) -> WalletTransaction:
        wallet = cls._lock_wallet(user)

        # Because the wallet row is now locked, a second call for the same
        # user racing against this one blocks here until this transaction
        # commits — so this idempotency check is race-safe even though it
        # isn't itself covered by a database-level lock: by the time a
        # concurrent duplicate call reaches this line, the first call's
        # transaction has already committed (or rolled back), so the
        # duplicate will reliably see it (or not) with no window for both
        # calls to pass the check simultaneously. The unique constraint on
        # idempotency_key is the backstop in case that reasoning is ever
        # wrong (e.g. isolation level changes).
        if idempotency_key:
            existing = WalletTransaction.objects.filter(idempotency_key=idempotency_key).first()
            if existing is not None:
                logger.info("Duplicate wallet transaction suppressed [idempotency_key=%s]", idempotency_key)
                return existing

        amount = Decimal(amount)
        new_balance = wallet.balance + amount
        if new_balance < 0:
            raise InsufficientBalanceError(
                message=f"This operation would result in a negative balance ({new_balance})."
            )

        txn = WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type=transaction_type,
            amount=amount,
            balance_after=new_balance,
            idempotency_key=idempotency_key,
            description=description,
            task_submission=task_submission,
            withdrawal=withdrawal,
            created_by=created_by,
        )
        wallet.balance = new_balance
        wallet.save(update_fields=["balance"])

        logger.info(
            "Wallet transaction recorded [wallet_id=%s, type=%s, amount=%s, balance_after=%s]",
            wallet.id,
            transaction_type,
            amount,
            new_balance,
        )
        transaction_recorded.send(sender=cls, wallet_transaction=txn)
        return txn

    @classmethod
    def recompute_balance_from_ledger(cls, user) -> Decimal:
        """Sums the immutable ledger from scratch — used by tests (and
        could back an admin/ops reconciliation job) to verify the cached
        Wallet.balance never drifts from the sum of its transactions.
        """
        wallet = cls.get_or_create_wallet(user)
        total = wallet.transactions.aggregate(total=Sum("amount"))["total"]
        return total if total is not None else Decimal("0.00")

    @classmethod
    def summary(cls, user) -> dict:
        wallet = cls.get_or_create_wallet(user)
        total_earned = (
            wallet.transactions.filter(
                transaction_type__in=[
                    TransactionType.TASK_REWARD,
                    TransactionType.REFERRAL_REWARD,
                    TransactionType.BONUS,
                ]
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        # Local import: wallet reads submission state for a dashboard
        # summary, but this is a read-only report query, not a mutation or
        # side effect — it doesn't create the same coupling risk that
        # importing submissions' *services* would. Kept local anyway so the
        # module-level import graph between the two apps stays one-directional.
        from apps.submissions.models import SubmissionStatus, TaskSubmission

        pending_rewards = (
            TaskSubmission.objects.filter(
                user=user,
                status__in=[
                    SubmissionStatus.STARTED,
                    SubmissionStatus.PENDING,
                    SubmissionStatus.UNDER_REVIEW,
                ],
            ).aggregate(total=Sum("task__reward_amount"))["total"]
            or Decimal("0.00")
        )

        return {
            "balance": wallet.balance,
            "total_earned": total_earned,
            "pending_rewards": pending_rewards,
        }
