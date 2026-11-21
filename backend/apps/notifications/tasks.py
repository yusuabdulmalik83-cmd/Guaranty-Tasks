import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("guaranty")


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_notification_email(self, notification_id: str):
    from .models import Notification

    try:
        notification = Notification.objects.select_related("user").get(id=notification_id)
    except Notification.DoesNotExist:
        logger.warning("send_notification_email: notification %s no longer exists", notification_id)
        return

    try:
        send_mail(
            notification.title,
            notification.message,
            settings.DEFAULT_FROM_EMAIL,
            [notification.user.email],
        )
        notification.email_sent = True
        notification.save(update_fields=["email_sent"])
    except Exception as exc:
        logger.exception("send_notification_email delivery failed [notification_id=%s]", notification_id)
        raise self.retry(exc=exc)
