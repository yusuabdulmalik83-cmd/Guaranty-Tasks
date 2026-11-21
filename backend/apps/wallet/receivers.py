import logging

from django.dispatch import receiver

from apps.submissions.signals import submission_approved

from .models import TransactionType
from .services import WalletService

logger = logging.getLogger("guaranty")


@receiver(submission_approved)
def create_task_reward(sender, submission, **kwargs):
    """Runs synchronously, inside the same `transaction.atomic()` block as
    the approval itself (see SubmissionService.approve). If this raises,
    the whole approval rolls back — a submission can never end up APPROVED
    without its reward having actually been credited, and vice versa.

    The idempotency key is derived from the submission id, not generated
    fresh each call, so if this receiver somehow runs twice for the same
    submission (a bug, a signal reconnected twice, etc.) the second run is
    a safe no-op instead of a double payout.
    """
    WalletService.record_transaction(
        user=submission.user,
        transaction_type=TransactionType.TASK_REWARD,
        amount=submission.task.reward_amount,
        idempotency_key=f"task_reward:{submission.id}",
        description=f"Reward for task: {submission.task.title}",
        task_submission=submission,
    )
    logger.info("Task reward credited [submission_id=%s, user_id=%s]", submission.id, submission.user_id)
