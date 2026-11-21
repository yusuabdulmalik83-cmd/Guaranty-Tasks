from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class ReferralStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"  # relationship exists, not yet qualified
    QUALIFIED = "QUALIFIED", "Qualified"  # qualifying task approved; reward being issued
    REWARDED = "REWARDED", "Rewarded"  # $0.50 credited to the referrer
    BLOCKED = "BLOCKED", "Blocked"  # flagged as abusive — will never be rewarded


class Referral(BaseModel):
    """One row per *referred* user (hence the OneToOneField) — the
    relationship itself (`User.referred_by`) was already recorded at
    registration in Phase 2; this model tracks whether that relationship
    has gone on to actually qualify for and receive the referral reward.

    Note on "circular referrals": `User.referred_by` can only ever be set
    once, at account creation, and never changed afterward (no endpoint
    exists to reassign it). Since an existing account can't retroactively
    acquire a referrer, the referred_by graph is structurally a forest —
    cycles (A refers B, B refers A, ...) are impossible by construction,
    not just prevented by a runtime check.
    """

    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referrals_made"
    )
    referred_user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="referral_record"
    )
    status = models.CharField(max_length=15, choices=ReferralStatus.choices, default=ReferralStatus.PENDING, db_index=True)

    qualifying_submission = models.ForeignKey(
        "submissions.TaskSubmission",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    qualified_at = models.DateTimeField(null=True, blank=True)
    rewarded_at = models.DateTimeField(null=True, blank=True)
    blocked_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "referrals"
        constraints = [
            # Belt-and-suspenders alongside the equivalent constraint on
            # User (Phase 1) and the explicit check in ReferralService.
            models.CheckConstraint(
                check=~models.Q(referrer=models.F("referred_user")), name="referral_cannot_self_refer"
            ),
        ]
        indexes = [models.Index(fields=["referrer", "status"])]

    def __str__(self):
        return f"{self.referrer_id} referred {self.referred_user_id} ({self.status})"
