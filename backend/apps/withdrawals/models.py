from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import BaseModel


class WithdrawalStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    PROCESSING = "PROCESSING", "Processing"
    PAID = "PAID", "Paid"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"


class DestinationType(models.TextChoices):
    PAYPAL = "PAYPAL", "PayPal"
    BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
    MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money"


class Withdrawal(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="withdrawals")
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )

    destination_type = models.CharField(max_length=20, choices=DestinationType.choices)
    # Schematic for this phase: a real production deployment would
    # tokenize/encrypt these details (via a PCI-compliant vault or the
    # provider's own tokenization) rather than storing raw account/contact
    # info in the application database. Documented here rather than
    # silently glossed over — see README.
    destination_details = models.JSONField(default=dict)

    status = models.CharField(
        max_length=15, choices=WithdrawalStatus.choices, default=WithdrawalStatus.PENDING, db_index=True
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_withdrawals",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=500, blank=True)

    provider_transaction_id = models.CharField(max_length=150, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "withdrawals"
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["user", "status"]),
        ]
        constraints = [
            models.CheckConstraint(check=models.Q(amount__gt=0), name="withdrawal_amount_positive"),
        ]

    def __str__(self):
        return f"Withdrawal({self.user_id}, {self.amount}, {self.status})"
