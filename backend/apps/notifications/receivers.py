import logging

from django.dispatch import receiver

from apps.fraud.signals import security_event_recorded
from apps.submissions.signals import submission_approved, submission_rejected
from apps.tasks.signals import task_published
from apps.users.models import User, UserStatus
from apps.wallet.models import TransactionType
from apps.wallet.signals import transaction_recorded
from apps.withdrawals.signals import withdrawal_approved, withdrawal_rejected, withdrawal_requested

from .models import NotificationType
from .services import NotificationService

logger = logging.getLogger("guaranty")


def _safe_notify(**kwargs):
    """Every receiver in this module routes through here. A notification
    failure must never break the business action that triggered it — a
    task approval, a wallet credit, a withdrawal decision — so exceptions
    are logged and swallowed, never re-raised. This is a deliberate
    departure from the pattern used for e.g. wallet's reward receiver
    (Phase 4), which *does* let exceptions propagate so a reward and its
    triggering approval commit or roll back together. That coupling makes
    sense for two things that must stay consistent with each other;
    notifications are a best-effort side channel, not part of that
    consistency guarantee, so they're isolated instead.
    """
    try:
        NotificationService.notify(**kwargs)
    except Exception:
        logger.exception(
            "Failed to create notification [type=%s, user_id=%s]",
            kwargs.get("notification_type"),
            getattr(kwargs.get("user"), "id", None),
        )


@receiver(submission_approved)
def notify_task_approved(sender, submission, **kwargs):
    _safe_notify(
        user=submission.user,
        notification_type=NotificationType.TASK_APPROVED,
        title="Task approved",
        message=f'Your submission for "{submission.task.title}" was approved.',
        metadata={"submission_id": str(submission.id), "task_id": str(submission.task_id)},
    )


@receiver(submission_rejected)
def notify_task_rejected(sender, submission, **kwargs):
    _safe_notify(
        user=submission.user,
        notification_type=NotificationType.TASK_REJECTED,
        title="Task rejected",
        message=f'Your submission for "{submission.task.title}" was rejected: {submission.rejection_reason}',
        metadata={"submission_id": str(submission.id), "task_id": str(submission.task_id)},
    )


# Only reward-type transactions get a user-facing notification — internal
# bookkeeping (a withdrawal reservation debit, a withdrawal reversal
# credit, an admin adjustment) doesn't need a push notification of its
# own; withdrawal state changes already get their own notifications below.
_TRANSACTION_NOTIFICATIONS = {
    TransactionType.TASK_REWARD: (NotificationType.REWARD_RECEIVED, "Reward received"),
    TransactionType.REFERRAL_REWARD: (NotificationType.REFERRAL_REWARD, "Referral reward"),
}


@receiver(transaction_recorded)
def notify_on_wallet_transaction(sender, wallet_transaction, **kwargs):
    mapping = _TRANSACTION_NOTIFICATIONS.get(wallet_transaction.transaction_type)
    if mapping is None:
        return
    notification_type, title = mapping
    _safe_notify(
        user=wallet_transaction.wallet.user,
        notification_type=notification_type,
        title=title,
        message=f"You received ${wallet_transaction.amount}. {wallet_transaction.description}".strip(),
        metadata={"transaction_id": str(wallet_transaction.id), "amount": str(wallet_transaction.amount)},
    )


@receiver(withdrawal_requested)
def notify_withdrawal_requested(sender, withdrawal, **kwargs):
    _safe_notify(
        user=withdrawal.user,
        notification_type=NotificationType.WITHDRAWAL_REQUESTED,
        title="Withdrawal requested",
        message=f"Your withdrawal request for ${withdrawal.amount} has been received and is pending review.",
        metadata={"withdrawal_id": str(withdrawal.id)},
    )


@receiver(withdrawal_approved)
def notify_withdrawal_approved(sender, withdrawal, **kwargs):
    _safe_notify(
        user=withdrawal.user,
        notification_type=NotificationType.WITHDRAWAL_APPROVED,
        title="Withdrawal approved",
        message=f"Your withdrawal request for ${withdrawal.amount} has been approved and will be processed soon.",
        metadata={"withdrawal_id": str(withdrawal.id)},
    )


@receiver(withdrawal_rejected)
def notify_withdrawal_rejected(sender, withdrawal, **kwargs):
    _safe_notify(
        user=withdrawal.user,
        notification_type=NotificationType.WITHDRAWAL_REJECTED,
        title="Withdrawal rejected",
        message=f"Your withdrawal request for ${withdrawal.amount} was rejected: {withdrawal.rejection_reason}",
        metadata={"withdrawal_id": str(withdrawal.id)},
    )


# Only these event types are surfaced to the affected user as a "security
# warning" — the rest (rapid account creation, submission/withdrawal/
# referral velocity) describe patterns worth an *admin's* attention, not
# something the account owner needs to be told about. Telling a bad actor
# "we noticed your suspicious pattern" would be actively counterproductive.
_USER_FACING_SECURITY_EVENTS = {"NEW_DEVICE_LOGIN", "MULTIPLE_FAILED_LOGINS"}


@receiver(security_event_recorded)
def notify_security_warning(sender, event, **kwargs):
    if event.user_id is None or event.event_type not in _USER_FACING_SECURITY_EVENTS:
        return
    _safe_notify(
        user=event.user,
        notification_type=NotificationType.SECURITY_WARNING,
        title="Security notice",
        message=event.description or "We noticed unusual activity on your account.",
        metadata={"event_id": str(event.id)},
    )


@receiver(task_published)
def notify_task_available(sender, task, **kwargs):
    recipients = User.objects.filter(status=UserStatus.ACTIVE, is_email_verified=True)
    try:
        NotificationService.broadcast(
            notification_type=NotificationType.TASK_AVAILABLE,
            title="New task available",
            message=f'A new task is available: "{task.title}" (${task.reward_amount}).',
            user_queryset=recipients,
            metadata={"task_id": str(task.id)},
        )
    except Exception:
        logger.exception("Failed to broadcast task-available notification [task_id=%s]", task.id)
