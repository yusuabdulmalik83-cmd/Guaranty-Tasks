from decimal import Decimal

from django.db.models import Sum


class DashboardService:
    """Pulls one summary number from each domain app for the admin
    dashboard. Every model import is deferred into the method body —
    admin_panel is intentionally the *only* app allowed to reach into
    every other domain's models this way (it's explicitly the
    cross-cutting reporting layer the blueprint calls for), but even here,
    module-level imports across seven apps would make this file's import
    graph a headache to reason about, so the deferral discipline used
    everywhere else in this codebase still applies.
    """

    @staticmethod
    def summary() -> dict:
        from apps.fraud.models import SecurityEvent
        from apps.referrals.models import Referral, ReferralStatus
        from apps.submissions.models import SubmissionStatus, TaskSubmission
        from apps.tasks.models import Task, TaskStatus
        from apps.users.models import User, UserStatus
        from apps.wallet.models import Wallet
        from apps.withdrawals.models import Withdrawal, WithdrawalStatus

        total_wallet_balance = Wallet.objects.aggregate(total=Sum("balance"))["total"] or Decimal("0.00")

        return {
            "users": {
                "total": User.objects.count(),
                "active": User.objects.filter(status=UserStatus.ACTIVE).count(),
                "suspended": User.objects.filter(status=UserStatus.SUSPENDED).count(),
                "pending_verification": User.objects.filter(status=UserStatus.PENDING_VERIFICATION).count(),
            },
            "tasks": {
                "total": Task.objects.count(),
                "active": Task.objects.filter(status=TaskStatus.ACTIVE).count(),
            },
            "submissions": {
                "pending_review": TaskSubmission.objects.filter(
                    status__in=[SubmissionStatus.PENDING, SubmissionStatus.UNDER_REVIEW]
                ).count(),
                "approved": TaskSubmission.objects.filter(status=SubmissionStatus.APPROVED).count(),
            },
            "withdrawals": {
                "pending_review": Withdrawal.objects.filter(status=WithdrawalStatus.PENDING).count(),
                "processing": Withdrawal.objects.filter(status=WithdrawalStatus.PROCESSING).count(),
                "paid": Withdrawal.objects.filter(status=WithdrawalStatus.PAID).count(),
            },
            "referrals": {
                "total": Referral.objects.count(),
                "rewarded": Referral.objects.filter(status=ReferralStatus.REWARDED).count(),
            },
            "wallet": {
                "total_balance_held": total_wallet_balance,
            },
            "fraud": {
                "unresolved_events": SecurityEvent.objects.filter(resolved=False).count(),
            },
        }
