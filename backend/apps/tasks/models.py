from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class TaskCategory(models.TextChoices):
    SOCIAL_MEDIA = "SOCIAL_MEDIA", "Social Media"
    WEBSITE_VISIT = "WEBSITE_VISIT", "Website Visit"
    SURVEY = "SURVEY", "Survey"
    APP_PROMOTION = "APP_PROMOTION", "App Promotion"
    CONTENT_ENGAGEMENT = "CONTENT_ENGAGEMENT", "Content Engagement"
    CPA_OFFER = "CPA_OFFER", "CPA Offer"
    OTHER = "OTHER", "Other"


class TaskStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    ACTIVE = "ACTIVE", "Active"
    PAUSED = "PAUSED", "Paused"
    EXPIRED = "EXPIRED", "Expired"
    COMPLETED = "COMPLETED", "Completed"
    ARCHIVED = "ARCHIVED", "Archived"


class VerificationMethod(models.TextChoices):
    MANUAL_REVIEW = "MANUAL_REVIEW", "Manual Review"
    # Reserved for a future integration with a platform offering genuine
    # server-to-server verification. Intentionally not selectable yet — see
    # TaskAdminSerializer.validate_verification_method — because claiming
    # automatic verification without a real provider wired up would be a
    # false claim the blueprint explicitly forbids.
    EXTERNAL_API = "EXTERNAL_API", "External API (not yet available)"


class Task(BaseModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=TaskCategory.choices)
    reward_amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    instructions = models.TextField(blank=True)
    target_url = models.URLField(blank=True)

    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    # "Daily/global limits" + "Maximum completions" from the blueprint are
    # implemented as: daily_limit (per calendar day, all users combined) and
    # max_completions (lifetime cap, all users combined). Both blank = unlimited.
    daily_limit = models.PositiveIntegerField(
        null=True, blank=True, help_text="Max completions (started+pending+approved) per calendar day, across all users."
    )
    max_completions = models.PositiveIntegerField(
        null=True, blank=True, help_text="Lifetime cap on completions across all users."
    )

    proof_required = models.BooleanField(default=True)
    proof_instructions = models.TextField(
        blank=True, help_text="Shown to the user describing exactly what proof to submit."
    )
    verification_method = models.CharField(
        max_length=20, choices=VerificationMethod.choices, default=VerificationMethod.MANUAL_REVIEW
    )

    # Phase 5 (referrals): whether an approved submission of this task
    # counts as the referred user's "eligible task" for qualifying their
    # referrer's $0.50 reward. Defaults to True (any task qualifies) —
    # admins can exclude specific low-value or promotional tasks from
    # counting toward referral qualification.
    counts_toward_referral = models.BooleanField(default=True)

    status = models.CharField(max_length=15, choices=TaskStatus.choices, default=TaskStatus.DRAFT, db_index=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_tasks"
    )

    class Meta:
        db_table = "tasks"
        indexes = [
            models.Index(fields=["status", "category"]),
            models.Index(fields=["starts_at", "ends_at"]),
        ]
        constraints = [
            models.CheckConstraint(check=models.Q(reward_amount__gt=0), name="task_reward_amount_positive"),
        ]

    def __str__(self):
        return self.title

    @property
    def is_within_window(self) -> bool:
        now = timezone.now()
        if self.starts_at and now < self.starts_at:
            return False
        if self.ends_at and now > self.ends_at:
            return False
        return True
