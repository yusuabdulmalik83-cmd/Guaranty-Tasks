from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class SecurityEventType(models.TextChoices):
    MULTIPLE_FAILED_LOGINS = "MULTIPLE_FAILED_LOGINS", "Multiple Failed Logins"
    NEW_DEVICE_LOGIN = "NEW_DEVICE_LOGIN", "New Device Login"
    RAPID_ACCOUNT_CREATION = "RAPID_ACCOUNT_CREATION", "Rapid Account Creation"
    HIGH_SUBMISSION_VELOCITY = "HIGH_SUBMISSION_VELOCITY", "High Submission Velocity"
    SUSPICIOUS_WITHDRAWAL_PATTERN = "SUSPICIOUS_WITHDRAWAL_PATTERN", "Suspicious Withdrawal Pattern"
    SUSPICIOUS_REFERRAL_PATTERN = "SUSPICIOUS_REFERRAL_PATTERN", "Suspicious Referral Pattern"
    OTHER = "OTHER", "Other"


class Device(BaseModel):
    """A crude device fingerprint (hashed user-agent) tied to a user,
    tracked from successful logins. Not real device fingerprinting (no
    client-side JS collecting canvas/font/etc signals) — a
    coarser-but-honest signal for "has this user logged in from something
    that looks like this before", which is enough to detect a genuinely
    new device without needing any client-side integration.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="devices")
    fingerprint = models.CharField(max_length=64)
    user_agent = models.CharField(max_length=500, blank=True)
    login_count = models.PositiveIntegerField(default=0)
    last_seen_at = models.DateTimeField(auto_now=True)
    is_trusted = models.BooleanField(default=False)

    class Meta:
        db_table = "devices"
        constraints = [
            models.UniqueConstraint(fields=["user", "fingerprint"], name="unique_device_per_user"),
        ]

    def __str__(self):
        return f"Device({self.user_id}, {self.fingerprint[:8]}...)"


class LoginAttempt(BaseModel):
    """Logged for *every* login attempt, success or failure — including
    attempts against an email with no matching account (`user` stays
    null), since brute-force detection needs the full picture regardless
    of whether the target account exists. This is purely a security log;
    it's never used to reveal account existence back to the client (login
    itself already gives a generic error either way).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="login_attempts"
    )
    email = models.EmailField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    was_successful = models.BooleanField()

    class Meta:
        db_table = "login_attempts"
        indexes = [
            models.Index(fields=["email", "created_at"]),
            models.Index(fields=["ip_address", "created_at"]),
        ]

    def __str__(self):
        return f"LoginAttempt({self.email}, success={self.was_successful})"


class SecurityEvent(BaseModel):
    """One row per detected signal, each carrying the risk-score points it
    contributed *at the time it was recorded* (`points_awarded`) — so if
    the point weightings are tuned later, historical events keep the score
    they actually contributed rather than silently changing meaning.

    Unlike WalletTransaction, this model is not fully immutable: the
    `resolved`/`resolved_by`/`resolved_at`/`resolution_notes` fields are
    meant to change when an admin reviews the event (see
    FraudService.resolve_event). Everything else about an event is
    write-once in practice, enforced by convention (only FraudService
    creates these) rather than a hard model-level block, since resolution
    itself is a legitimate, expected mutation.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="security_events"
    )
    event_type = models.CharField(max_length=40, choices=SecurityEventType.choices)
    points_awarded = models.SmallIntegerField(
        help_text="This event's contribution to the user's risk score at the time it was recorded."
    )
    description = models.CharField(max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resolved_security_events",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "security_events"
        indexes = [
            models.Index(fields=["user", "resolved"]),
            models.Index(fields=["event_type"]),
        ]

    def __str__(self):
        return f"{self.event_type} ({self.points_awarded:+d}) -> user {self.user_id}"
