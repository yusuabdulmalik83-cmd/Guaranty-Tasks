from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class NotificationType(models.TextChoices):
    TASK_AVAILABLE = "TASK_AVAILABLE", "Task Available"
    TASK_APPROVED = "TASK_APPROVED", "Task Approved"
    TASK_REJECTED = "TASK_REJECTED", "Task Rejected"
    REWARD_RECEIVED = "REWARD_RECEIVED", "Reward Received"
    REFERRAL_REWARD = "REFERRAL_REWARD", "Referral Reward"
    WITHDRAWAL_REQUESTED = "WITHDRAWAL_REQUESTED", "Withdrawal Requested"
    WITHDRAWAL_APPROVED = "WITHDRAWAL_APPROVED", "Withdrawal Approved"
    WITHDRAWAL_REJECTED = "WITHDRAWAL_REJECTED", "Withdrawal Rejected"
    SECURITY_WARNING = "SECURITY_WARNING", "Security Warning"
    SYSTEM_ANNOUNCEMENT = "SYSTEM_ANNOUNCEMENT", "System Announcement"


class Notification(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    notification_type = models.CharField(max_length=30, choices=NotificationType.choices)
    title = models.CharField(max_length=200)
    message = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)

    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    email_sent = models.BooleanField(default=False)

    class Meta:
        db_table = "notifications"
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["notification_type"]),
        ]

    def __str__(self):
        return f"{self.notification_type} -> user {self.user_id}"


class NotificationPreference(BaseModel):
    """One per user. In-app notifications are never optional — only
    whether an email is *also* sent is user-controlled. Created lazily via
    `NotificationService.get_or_create_preference` rather than at
    registration, so this app doesn't need a hook into Phase 2's
    registration flow just to pre-create a row every user may never
    bother to change from its default.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preference"
    )
    email_enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "notification_preferences"

    def __str__(self):
        return f"Preferences({self.user_id}, email={self.email_enabled})"
