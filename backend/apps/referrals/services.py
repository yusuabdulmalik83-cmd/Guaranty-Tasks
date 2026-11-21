import logging
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService

from .exceptions import ReferralAlreadyRewardedError, ReferralNotFoundError, SelfReferralError
from .models import Referral, ReferralStatus

logger = logging.getLogger("guaranty")


class ReferralService:
    @staticmethod
    @transaction.atomic
    def create_referral(*, referrer, referred_user) -> Referral:
        """Called from the `user_referred` signal receiver right after a
        referred registration. Idempotent via get_or_create — a given
        referred user can only ever have one Referral row (OneToOneField),
        so calling this twice for the same referred_user is a no-op.
        """
        if referrer.id == referred_user.id:
            # Should already be structurally impossible (a brand-new user
            # can't name their own not-yet-existent account as referrer),
            # but checked explicitly rather than relying solely on the
            # database constraint to surface a clean domain error.
            raise SelfReferralError()

        referral, created = Referral.objects.get_or_create(
            referred_user=referred_user,
            defaults={"referrer": referrer, "status": ReferralStatus.PENDING},
        )
        if created:
            logger.info(
                "Referral relationship recorded [referrer_id=%s, referred_user_id=%s]",
                referrer.id,
                referred_user.id,
            )
        return referral

    @classmethod
    @transaction.atomic
    def try_qualify(cls, *, submission) -> Referral | None:
        """Called from the `submission_approved` signal receiver. Returns
        the Referral if this approval qualified (and paid) one, else None.

        Because the lookup filters on `status=PENDING` and qualification
        immediately flips the status away from PENDING under a row lock,
        a referred user's *second* (or later) approved task can never
        re-trigger a reward — the query simply won't find a PENDING row
        for them anymore. The wallet idempotency key
        (`referral_reward:{referral.id}`) is a second, independent guard
        against a duplicate payout even if this status-based guard were
        ever bypassed.
        """
        task = submission.task
        if not task.counts_toward_referral:
            return None

        referral = (
            Referral.objects.select_for_update()
            .filter(referred_user=submission.user, status=ReferralStatus.PENDING)
            .first()
        )
        if referral is None:
            # No referrer, or already qualified/rewarded/blocked.
            return None

        now = timezone.now()
        referral.status = ReferralStatus.QUALIFIED
        referral.qualifying_submission = submission
        referral.qualified_at = now
        referral.save(update_fields=["status", "qualifying_submission", "qualified_at"])

        reward_amount = Decimal(settings.REFERRAL_REWARD_AMOUNT)
        WalletService.record_transaction(
            user=referral.referrer,
            transaction_type=TransactionType.REFERRAL_REWARD,
            amount=reward_amount,
            idempotency_key=f"referral_reward:{referral.id}",
            description=f"Referral reward for {referral.referred_user.email}",
        )

        referral.status = ReferralStatus.REWARDED
        referral.rewarded_at = now
        referral.save(update_fields=["status", "rewarded_at"])

        logger.info(
            "Referral reward issued [referral_id=%s, referrer_id=%s, submission_id=%s]",
            referral.id,
            referral.referrer_id,
            submission.id,
        )
        return referral

    @staticmethod
    @transaction.atomic
    def block(*, referral_id, admin_user, reason: str) -> Referral:
        try:
            referral = Referral.objects.select_for_update().get(id=referral_id)
        except Referral.DoesNotExist:
            raise ReferralNotFoundError()

        if referral.status == ReferralStatus.REWARDED:
            raise ReferralAlreadyRewardedError()

        referral.status = ReferralStatus.BLOCKED
        referral.blocked_reason = reason
        referral.save(update_fields=["status", "blocked_reason"])
        logger.info("Referral blocked [referral_id=%s, admin_id=%s]", referral.id, admin_user.id)
        return referral
