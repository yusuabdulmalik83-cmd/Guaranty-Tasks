from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class TransactionType(models.TextChoices):
    TASK_REWARD = "TASK_REWARD", "Task Reward"
    REFERRAL_REWARD = "REFERRAL_REWARD", "Referral Reward"
    WITHDRAWAL = "WITHDRAWAL", "Withdrawal"
    WITHDRAWAL_REVERSAL = "WITHDRAWAL_REVERSAL", "Withdrawal Reversal"
    ADMIN_ADJUSTMENT = "ADMIN_ADJUSTMENT", "Admin Adjustment"
    BONUS = "BONUS", "Bonus"


class Wallet(BaseModel):
    """One per user. `balance` is a denormalized cache, not the source of
    truth — the source of truth is the sum of WalletTransaction.amount for
    this wallet. It's kept in sync atomically, under a row lock, every time
    a transaction is recorded (see WalletService), specifically so reads
    (dashboard, withdrawal eligibility checks) don't have to aggregate the
    whole ledger on every request. `apps.core.testing`/tests can verify the
    two never drift using `WalletService.recompute_balance_from_ledger`.
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wallet")
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "wallets"
        constraints = [
            models.CheckConstraint(check=models.Q(balance__gte=0), name="wallet_balance_non_negative"),
        ]

    def __str__(self):
        return f"Wallet({self.user_id})={self.balance}"


class WalletTransaction(BaseModel):
    """A single immutable ledger entry. `amount` is signed: positive for
    anything that credits the wallet (TASK_REWARD, REFERRAL_REWARD, BONUS,
    a positive ADMIN_ADJUSTMENT, WITHDRAWAL_REVERSAL), negative for
    anything that debits it (WITHDRAWAL, a negative ADMIN_ADJUSTMENT).
    `balance_after` snapshots the wallet balance immediately after this
    transaction was applied — a permanent, tamper-evident trail of the
    balance's trajectory over time, independent of the current cached
    Wallet.balance.
    """

    wallet = models.ForeignKey(Wallet, on_delete=models.PROTECT, related_name="transactions")
    transaction_type = models.CharField(max_length=25, choices=TransactionType.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)

    # Guarantees a given source event (e.g. "task reward for submission X")
    # can only ever post one ledger entry, even if whatever triggers it
    # (a signal, a retried request, a Celery retry) fires more than once.
    # Nullable+unique: many rows may have NULL, but any non-NULL value must
    # be unique — Postgres allows multiple NULLs under a unique constraint.
    idempotency_key = models.CharField(max_length=150, unique=True, null=True, blank=True)

    # Loose, explicit references to the source event rather than a generic
    # FK — we only ever reference a small known set of source models, and
    # explicit FKs are far easier to query/audit than a GenericForeignKey.
    task_submission = models.ForeignKey(
        "submissions.TaskSubmission",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="wallet_transactions",
    )
    withdrawal = models.ForeignKey(
        "withdrawals.Withdrawal",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="wallet_transactions",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text="Admin who created this entry — only ever set for ADMIN_ADJUSTMENT.",
    )

    class Meta:
        db_table = "wallet_transactions"
        indexes = [
            models.Index(fields=["wallet", "created_at"]),
            models.Index(fields=["transaction_type"]),
        ]

    def __str__(self):
        return f"{self.transaction_type} {self.amount} -> wallet {self.wallet_id}"

    def save(self, *args, **kwargs):
        # `self._state.adding` is True only for the initial, not-yet-persisted
        # save — not `self.pk is None`, since BaseModel assigns a UUID
        # client-side at instantiation, before the first save ever happens.
        if not self._state.adding:
            raise ValueError("WalletTransaction records are immutable and cannot be modified after creation.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("WalletTransaction records are immutable and cannot be deleted.")
