import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("guaranty")


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_otp_email(self, user_id: str, code: str):
    """`code` is intentionally never logged — only ever emailed."""
    from apps.users.models import User

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning("send_otp_email: user %s no longer exists", user_id)
        return

    subject = "Verify your Guaranty Tasks account"
    message = (
        f"Hi {user.full_name},\n\n"
        f"Your verification code is: {code}\n"
        f"This code expires in {settings.OTP_EXPIRY_MINUTES} minutes.\n\n"
        "If you didn't request this, you can safely ignore this email."
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception as exc:
        logger.exception("send_otp_email delivery failed [user_id=%s]", user_id)
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_password_reset_email(self, user_id: str, code: str):
    """`code` is intentionally never logged — only ever emailed."""
    from apps.users.models import User

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning("send_password_reset_email: user %s no longer exists", user_id)
        return

    subject = "Reset your Guaranty Tasks password"
    message = (
        f"Hi {user.full_name},\n\n"
        f"Your password reset code is: {code}\n"
        f"This code expires in {settings.PASSWORD_RESET_EXPIRY_MINUTES} minutes.\n\n"
        "If you didn't request this, you can safely ignore this email — "
        "your password will not be changed."
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception as exc:
        logger.exception("send_password_reset_email delivery failed [user_id=%s]", user_id)
        raise self.retry(exc=exc)
