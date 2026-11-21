import logging

from django.dispatch import receiver

from apps.accounts.signals import user_referred
from apps.submissions.signals import submission_approved

from .services import ReferralService

logger = logging.getLogger("guaranty")


@receiver(user_referred)
def create_referral_record(sender, referrer, referred_user, **kwargs):
    ReferralService.create_referral(referrer=referrer, referred_user=referred_user)


@receiver(submission_approved)
def qualify_referral_on_approval(sender, submission, **kwargs):
    """Runs in the same signal dispatch as wallet's `create_task_reward`
    (both listen to `submission_approved`) and inside the same
    `transaction.atomic()` block as the approval itself — so a task
    approval, its own reward, and any referral reward it happens to
    trigger all commit or roll back together as one unit.
    """
    ReferralService.try_qualify(submission=submission)
