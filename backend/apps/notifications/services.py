import logging

from django.db import transaction
from django.utils import timezone

from .exceptions import NotificationNotFoundError
from .models import Notification, NotificationPreference
from .tasks import send_notification_email

logger = logging.getLogger("guaranty")


class NotificationService:
    @staticmethod
    def get_or_create_preference(user) -> NotificationPreference:
        preference, _ = NotificationPreference.objects.get_or_create(user=user)
        return preference

    @classmethod
    @transaction.atomic
    def notify(
        cls,
        *,
        user,
        notification_type: str,
        title: str,
        message: str,
        metadata: dict | None = None,
        send_email: bool = True,
    ) -> Notification:
        notification = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
            metadata=metadata or {},
        )

        if send_email and cls.get_or_create_preference(user).email_enabled:
            # Deferred until the enclosing transaction actually commits —
            # this is very often called from inside a signal receiver
            # that's itself running inside another action's atomic block
            # (a task approval, a wallet credit, a withdrawal decision).
            # Enqueuing the Celery task immediately would let a fast
            # worker try to read this Notification row before the
            # transaction that created it has committed. Capturing
            # `notification.id` as a default argument (not a closure over
            # the loop variable) matters more in `broadcast()` below, but
            # the same discipline is used here for consistency.
            transaction.on_commit(lambda nid=notification.id: send_notification_email.delay(str(nid)))

        return notification

    @classmethod
    @transaction.atomic
    def broadcast(
        cls,
        *,
        notification_type: str,
        title: str,
        message: str,
        user_queryset,
        metadata: dict | None = None,
        send_email: bool = True,
    ) -> int:
        """Creates one Notification per user in `user_queryset` via
        `bulk_create` (a single INSERT) rather than looping
        `Notification.objects.create()` — the only part that still loops
        per-recipient is the email-preference check and Celery enqueue,
        since those aren't bulk-batchable the same way. At real scale
        (tens of thousands of active users), this per-recipient email loop
        would want to move to a batched/chunked Celery fan-out rather than
        one Python loop enqueuing one task per recipient synchronously
        inside the request — noted here rather than solved, since the
        blueprint doesn't specify expected user-base scale.
        """
        notifications = [
            Notification(
                user=recipient,
                notification_type=notification_type,
                title=title,
                message=message,
                metadata=metadata or {},
            )
            for recipient in user_queryset
        ]
        created = Notification.objects.bulk_create(notifications)

        if send_email:
            for notification in created:
                if cls.get_or_create_preference(notification.user).email_enabled:
                    transaction.on_commit(lambda nid=notification.id: send_notification_email.delay(str(nid)))

        return len(created)

    @staticmethod
    @transaction.atomic
    def mark_read(*, notification_id, user) -> Notification:
        try:
            notification = Notification.objects.select_for_update().get(id=notification_id, user=user)
        except Notification.DoesNotExist:
            raise NotificationNotFoundError()

        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at"])
        return notification

    @staticmethod
    def mark_all_read(*, user) -> int:
        return Notification.objects.filter(user=user, is_read=False).update(is_read=True, read_at=timezone.now())

    @classmethod
    @transaction.atomic
    def update_preference(cls, *, user, email_enabled: bool) -> NotificationPreference:
        preference = cls.get_or_create_preference(user)
        preference.email_enabled = email_enabled
        preference.save(update_fields=["email_enabled"])
        return preference
