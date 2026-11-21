import logging

from django.dispatch import receiver

from apps.accounts.signals import login_attempted, user_referred, user_registered
from apps.submissions.signals import submission_started
from apps.withdrawals.signals import withdrawal_requested

from .services import FraudService

logger = logging.getLogger("guaranty")


@receiver(login_attempted)
def track_login(sender, email, ip_address, user_agent, success, user, **kwargs):
    FraudService.record_login_attempt(
        email=email, ip_address=ip_address, user_agent=user_agent, success=success, user=user
    )


@receiver(user_registered)
def track_registration(sender, user, ip_address, user_agent, **kwargs):
    FraudService.check_registration_velocity(user=user, ip_address=ip_address)


@receiver(user_referred)
def track_referral(sender, referrer, referred_user, **kwargs):
    FraudService.check_referral_pattern(referrer=referrer, referred_user=referred_user)


@receiver(submission_started)
def track_submission(sender, submission, **kwargs):
    FraudService.check_submission_velocity(user=submission.user)


@receiver(withdrawal_requested)
def track_withdrawal(sender, withdrawal, **kwargs):
    FraudService.check_withdrawal_velocity(user=withdrawal.user)
