from django.db import models

from apps.core.models import BaseModel


class PaymentTransactionStatus(models.TextChoices):
    INITIATED = "INITIATED", "Initiated"
    SUCCEEDED = "SUCCEEDED", "Succeeded"
    FAILED = "FAILED", "Failed"


class PaymentTransaction(BaseModel):
    """One row per attempt to actually move money for a withdrawal — kept
    separate from `Withdrawal` (which is the single business-level record
    of the request) so retries, provider-side failures, and webhook
    confirmations all have somewhere to leave an audit trail without
    mutating the withdrawal's own history.
    """

    withdrawal = models.ForeignKey(
        "withdrawals.Withdrawal", on_delete=models.PROTECT, related_name="payment_transactions"
    )
    provider = models.CharField(max_length=30)
    provider_transaction_id = models.CharField(max_length=150, blank=True, db_index=True)
    status = models.CharField(
        max_length=15, choices=PaymentTransactionStatus.choices, default=PaymentTransactionStatus.INITIATED
    )
    error_message = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "payment_transactions"
        indexes = [models.Index(fields=["withdrawal", "status"])]

    def __str__(self):
        return f"{self.provider}:{self.provider_transaction_id or self.id} ({self.status})"
