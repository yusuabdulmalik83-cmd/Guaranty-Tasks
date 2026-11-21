import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.crypto import hash_secret
from apps.users.models import User

from .exceptions import SecurityEventNotFoundError
from .models import Device, LoginAttempt, SecurityEvent, SecurityEventType
from .signals import security_event_recorded

logger = logging.getLogger("guaranty")


class FraudService:
    """Every risk-score mutation goes through here — same discipline as
    WalletService for balances. Detection is deliberately soft: this
    service only ever *flags* (creates a SecurityEvent, nudges
    `risk_score`) — it never suspends an account or blocks an action on
    its own. The blueprint is explicit that one uncertain signal must not
    result in an automatic permanent ban, and no other app's business
    logic (login, task start, withdrawal request) currently reads
    `risk_score` to gate itself. What exists today is entirely
    detection-and-surface-for-review; using risk level to automatically
    hold specific actions is a deliberate next step, not implemented here.
    """

    @staticmethod
    def _clamp_score(score: int) -> int:
        return max(0, min(100, score))

    @classmethod
    @transaction.atomic
    def record_event(
        cls,
        *,
        user,
        event_type: str,
        points: int,
        description: str = "",
        ip_address: str | None = None,
        user_agent: str = "",
        metadata: dict | None = None,
    ) -> SecurityEvent:
        event = SecurityEvent.objects.create(
            user=user,
            event_type=event_type,
            points_awarded=points,
            description=description,
            ip_address=ip_address or None,
            user_agent=user_agent or "",
            metadata=metadata or {},
        )

        if user is not None:
            locked_user = User.objects.select_for_update().get(pk=user.pk)
            locked_user.risk_score = cls._clamp_score(locked_user.risk_score + points)
            locked_user.save(update_fields=["risk_score"])
            logger.info(
                "Security event recorded [user_id=%s, type=%s, points=%+d, new_score=%s]",
                user.id,
                event_type,
                points,
                locked_user.risk_score,
            )
        else:
            logger.info("Security event recorded [user=None, type=%s, points=%+d]", event_type, points)

        security_event_recorded.send(sender=cls, event=event)
        return event

    @classmethod
    @transaction.atomic
    def resolve_event(cls, *, event_id, admin_user, notes: str = "") -> SecurityEvent:
        """Marks an event reviewed and un-does its contribution to the
        user's risk score — resolving an event means an admin has looked
        at it and decided it wasn't (or is no longer) a concern, so it
        shouldn't keep counting against the account. The event row itself
        stays, for audit history; only its resolution fields and the
        user's score change.
        """
        try:
            event = SecurityEvent.objects.select_for_update().get(id=event_id)
        except SecurityEvent.DoesNotExist:
            raise SecurityEventNotFoundError()

        if event.resolved:
            return event

        event.resolved = True
        event.resolved_by = admin_user
        event.resolved_at = timezone.now()
        event.resolution_notes = notes
        event.save(update_fields=["resolved", "resolved_by", "resolved_at", "resolution_notes"])

        if event.user_id is not None:
            locked_user = User.objects.select_for_update().get(pk=event.user_id)
            locked_user.risk_score = cls._clamp_score(locked_user.risk_score - event.points_awarded)
            locked_user.save(update_fields=["risk_score"])

        logger.info("Security event resolved [event_id=%s, admin_id=%s]", event.id, admin_user.id)
        return event

    # ------------------------------------------------------------------
    # Login attempts + device tracking
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def record_login_attempt(cls, *, email: str, ip_address: str | None, user_agent: str, success: bool, user=None) -> LoginAttempt:
        attempt = LoginAttempt.objects.create(
            user=user,
            email=email,
            ip_address=ip_address or None,
            user_agent=user_agent or "",
            was_successful=success,
        )

        if success and user is not None:
            cls._track_device(user=user, user_agent=user_agent)
        elif not success:
            cls._check_login_failure_velocity(email=email, ip_address=ip_address, user=user)

        return attempt

    @classmethod
    def _track_device(cls, *, user, user_agent: str) -> None:
        # A stable, non-reversible fingerprint from the user agent alone —
        # crude (two people on the same browser/OS combo look identical),
        # but that's an acceptable false-negative rate for "flag genuinely
        # new devices", which just needs to catch clearly-different clients.
        fingerprint = hash_secret(user_agent or "unknown")[:32]

        device, created = Device.objects.get_or_create(
            user=user, fingerprint=fingerprint, defaults={"user_agent": user_agent or ""}
        )
        device.login_count += 1
        device.save(update_fields=["login_count", "last_seen_at"])

        if created:
            cls.record_event(
                user=user,
                event_type=SecurityEventType.NEW_DEVICE_LOGIN,
                points=10,
                description="Login from a previously unseen device/user-agent.",
                user_agent=user_agent,
                metadata={"fingerprint": fingerprint},
            )

    @classmethod
    def _check_login_failure_velocity(cls, *, email: str, ip_address: str | None, user) -> None:
        window_start = timezone.now() - timedelta(minutes=settings.FRAUD_LOGIN_FAILURE_WINDOW_MINUTES)
        recent_failures = LoginAttempt.objects.filter(
            email__iexact=email, was_successful=False, created_at__gte=window_start
        ).count()

        if recent_failures >= settings.FRAUD_LOGIN_FAILURE_THRESHOLD:
            cls.record_event(
                user=user,
                event_type=SecurityEventType.MULTIPLE_FAILED_LOGINS,
                points=20,
                description=(
                    f"{recent_failures} failed login attempts for {email} in "
                    f"{settings.FRAUD_LOGIN_FAILURE_WINDOW_MINUTES} minutes."
                ),
                ip_address=ip_address,
                metadata={"failure_count": recent_failures, "email": email},
            )

    # ------------------------------------------------------------------
    # Account creation velocity
    # ------------------------------------------------------------------

    @classmethod
    def check_registration_velocity(cls, *, user, ip_address: str | None) -> None:
        if not ip_address:
            return

        window_start = timezone.now() - timedelta(minutes=settings.FRAUD_REGISTRATION_VELOCITY_WINDOW_MINUTES)
        recent_count = User.objects.filter(registration_ip=ip_address, date_joined__gte=window_start).count()

        if recent_count >= settings.FRAUD_REGISTRATION_VELOCITY_THRESHOLD:
            cls.record_event(
                user=user,
                event_type=SecurityEventType.RAPID_ACCOUNT_CREATION,
                points=25,
                description=(
                    f"{recent_count} accounts registered from this IP in "
                    f"{settings.FRAUD_REGISTRATION_VELOCITY_WINDOW_MINUTES} minutes."
                ),
                ip_address=ip_address,
                metadata={"count": recent_count},
            )

    # ------------------------------------------------------------------
    # Task submission velocity
    # ------------------------------------------------------------------

    @classmethod
    def check_submission_velocity(cls, *, user) -> None:
        from apps.submissions.models import TaskSubmission  # local: fraud -> submissions kept out of the module-level graph

        window_start = timezone.now() - timedelta(minutes=settings.FRAUD_SUBMISSION_VELOCITY_WINDOW_MINUTES)
        recent_count = TaskSubmission.objects.filter(user=user, created_at__gte=window_start).count()

        if recent_count >= settings.FRAUD_SUBMISSION_VELOCITY_THRESHOLD:
            cls.record_event(
                user=user,
                event_type=SecurityEventType.HIGH_SUBMISSION_VELOCITY,
                points=15,
                description=(
                    f"{recent_count} tasks started in {settings.FRAUD_SUBMISSION_VELOCITY_WINDOW_MINUTES} minutes."
                ),
                metadata={"count": recent_count},
            )

    # ------------------------------------------------------------------
    # Withdrawal pattern
    # ------------------------------------------------------------------

    @classmethod
    def check_withdrawal_velocity(cls, *, user) -> None:
        from apps.withdrawals.models import Withdrawal  # local: fraud -> withdrawals kept out of the module-level graph

        window_start = timezone.now() - timedelta(hours=settings.FRAUD_WITHDRAWAL_VELOCITY_WINDOW_HOURS)
        recent_count = Withdrawal.objects.filter(user=user, created_at__gte=window_start).count()

        if recent_count >= settings.FRAUD_WITHDRAWAL_VELOCITY_THRESHOLD:
            cls.record_event(
                user=user,
                event_type=SecurityEventType.SUSPICIOUS_WITHDRAWAL_PATTERN,
                points=20,
                description=(
                    f"{recent_count} withdrawal requests in {settings.FRAUD_WITHDRAWAL_VELOCITY_WINDOW_HOURS} hours."
                ),
                metadata={"count": recent_count},
            )

    # ------------------------------------------------------------------
    # Referral pattern
    # ------------------------------------------------------------------

    @classmethod
    def check_referral_pattern(cls, *, referrer, referred_user) -> None:
        from apps.referrals.models import Referral  # local: fraud -> referrals kept out of the module-level graph

        if (
            referred_user.registration_ip
            and referrer.registration_ip
            and referred_user.registration_ip == referrer.registration_ip
        ):
            cls.record_event(
                user=referrer,
                event_type=SecurityEventType.SUSPICIOUS_REFERRAL_PATTERN,
                points=30,
                description=f"Referred user {referred_user.email} registered from the same IP as the referrer.",
                ip_address=referrer.registration_ip,
                metadata={"referred_user_id": str(referred_user.id)},
            )
            return

        window_start = timezone.now() - timedelta(hours=settings.FRAUD_REFERRAL_VELOCITY_WINDOW_HOURS)
        recent_count = Referral.objects.filter(referrer=referrer, created_at__gte=window_start).count()

        if recent_count >= settings.FRAUD_REFERRAL_VELOCITY_THRESHOLD:
            cls.record_event(
                user=referrer,
                event_type=SecurityEventType.SUSPICIOUS_REFERRAL_PATTERN,
                points=20,
                description=f"{recent_count} referrals in {settings.FRAUD_REFERRAL_VELOCITY_WINDOW_HOURS} hours.",
                metadata={"count": recent_count},
            )
