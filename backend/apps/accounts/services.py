import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.core.crypto import constant_time_compare, generate_numeric_code, hash_secret
from apps.users.models import User, UserStatus

from .exceptions import (
    AccountAlreadyVerifiedError,
    AccountNotVerifiedError,
    AccountSuspendedError,
    ExpiredOTPError,
    InvalidCredentialsError,
    InvalidOTPError,
    InvalidReferralCodeError,
    InvalidResetCodeError,
    OTPAttemptsExceededError,
    ResendCooldownError,
    ResetAttemptsExceededError,
    ResetCodeExpiredError,
)
from .models import EmailVerification, PasswordReset
from .signals import user_referred, user_registered
from .tasks import send_otp_email, send_password_reset_email

logger = logging.getLogger("guaranty")


def _blacklist_all_outstanding_tokens(user) -> None:
    """Logs the user out of every device/session.

    Used after a password change or reset, since a new password should
    invalidate tokens issued under the old one — otherwise a stolen refresh
    token would keep working right through a "security" password change.
    """
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


class RegistrationService:
    @staticmethod
    def resolve_referrer(referral_code: str | None) -> User | None:
        if not referral_code:
            return None
        try:
            return User.objects.get(referral_code=referral_code.strip().upper())
        except User.DoesNotExist:
            raise InvalidReferralCodeError()

    @classmethod
    @transaction.atomic
    def register(
        cls,
        *,
        full_name: str,
        email: str,
        password: str,
        referral_code: str | None = None,
        ip_address: str | None = None,
        user_agent: str = "",
    ) -> User:
        referrer = cls.resolve_referrer(referral_code)
        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            referred_by=referrer,
            registration_ip=ip_address or None,
        )
        OTPService.issue_email_verification(user)
        if referrer is not None:
            user_referred.send(sender=cls, referrer=referrer, referred_user=user)
        user_registered.send(sender=cls, user=user, ip_address=ip_address, user_agent=user_agent)
        logger.info("User registered [user_id=%s, referred=%s]", user.id, referrer is not None)
        return user


class OTPService:
    @staticmethod
    def _latest_active_verification(user) -> EmailVerification | None:
        return (
            EmailVerification.objects.filter(user=user, is_used=False)
            .order_by("-created_at")
            .first()
        )

    @classmethod
    def issue_email_verification(cls, user, *, enforce_cooldown: bool = False) -> EmailVerification:
        if user.is_email_verified:
            raise AccountAlreadyVerifiedError()

        if enforce_cooldown:
            latest = cls._latest_active_verification(user)
            if latest is not None:
                elapsed = (timezone.now() - latest.created_at).total_seconds()
                cooldown = settings.OTP_RESEND_COOLDOWN_SECONDS
                if elapsed < cooldown:
                    raise ResendCooldownError(
                        message=f"Please wait {int(cooldown - elapsed)}s before requesting a new code."
                    )

        # Invalidate any previously issued, still-active codes for this user
        # so only the most recently sent code can ever be used.
        EmailVerification.objects.filter(user=user, is_used=False).update(is_used=True)

        code = generate_numeric_code(settings.OTP_LENGTH)
        verification = EmailVerification.objects.create(
            user=user,
            code_hash=hash_secret(code),
            expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
            max_attempts=settings.OTP_MAX_ATTEMPTS,
        )
        send_otp_email.delay(str(user.id), code)
        return verification

    @classmethod
    def verify_email(cls, *, user, code: str) -> User:
        verification_error = None

        with transaction.atomic():
            if user.is_email_verified:
                raise AccountAlreadyVerifiedError()

            verification = (
                EmailVerification.objects.select_for_update()
                .filter(user=user, is_used=False)
                .order_by("-created_at")
                .first()
            )
            if verification is None:
                raise InvalidOTPError()
            if verification.attempts_exceeded:
                raise OTPAttemptsExceededError()
            if verification.is_expired:
                raise ExpiredOTPError()

            if not constant_time_compare(hash_secret(code), verification.code_hash):
                verification.attempts += 1
                verification.save(update_fields=["attempts"])
                if verification.attempts_exceeded:
                    verification_error = OTPAttemptsExceededError()
                else:
                    verification_error = InvalidOTPError()
            else:
                verification.is_used = True
                verification.save(update_fields=["is_used"])

                user.is_email_verified = True
                if user.status == UserStatus.PENDING_VERIFICATION:
                    user.status = UserStatus.ACTIVE
                user.save(update_fields=["is_email_verified", "status"])
                logger.info("Email verified [user_id=%s]", user.id)

        if verification_error is not None:
            raise verification_error

        return user

class AuthService:
    @staticmethod
    def check_login_eligibility(user: User) -> None:
        """Raised from the login serializer after credentials already check
        out, so these checks never leak whether an email/password pair was
        wrong versus merely unverified/suspended.
        """
        if user.status == UserStatus.SUSPENDED:
            raise AccountSuspendedError()
        if not user.is_email_verified or user.status == UserStatus.PENDING_VERIFICATION:
            raise AccountNotVerifiedError()


class PasswordResetService:
    @classmethod
    def request_reset(cls, *, email: str) -> None:
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            # Deliberately silent — the caller always returns the same
            # generic response regardless, to avoid user enumeration.
            logger.info("Password reset requested for an unregistered email")
            return

        PasswordReset.objects.filter(user=user, is_used=False).update(is_used=True)

        code = generate_numeric_code(settings.PASSWORD_RESET_CODE_LENGTH)
        PasswordReset.objects.create(
            user=user,
            code_hash=hash_secret(code),
            expires_at=timezone.now() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRY_MINUTES),
            max_attempts=settings.PASSWORD_RESET_MAX_ATTEMPTS,
        )
        send_password_reset_email.delay(str(user.id), code)
        logger.info("Password reset code issued [user_id=%s]", user.id)

    @classmethod
    def confirm_reset(cls, *, email: str, code: str, new_password: str) -> User:
        invalid_code_error = None
        user = None

        with transaction.atomic():
            try:
                user = User.objects.select_for_update().get(email__iexact=email)
            except User.DoesNotExist:
                # Same error as a wrong code — never confirm account existence.
                raise InvalidResetCodeError()

            reset = (
                PasswordReset.objects.select_for_update()
                .filter(user=user, is_used=False)
                .order_by("-created_at")
                .first()
            )
            if reset is None:
                raise InvalidResetCodeError()
            if reset.attempts_exceeded:
                raise ResetAttemptsExceededError()
            if reset.is_expired:
                raise ResetCodeExpiredError()

            if not constant_time_compare(hash_secret(code), reset.code_hash):
                reset.attempts += 1
                reset.save(update_fields=["attempts"])
                if reset.attempts_exceeded:
                    invalid_code_error = ResetAttemptsExceededError()
                else:
                    invalid_code_error = InvalidResetCodeError()
            else:
                reset.is_used = True
                reset.save(update_fields=["is_used"])

                user.set_password(new_password)
                user.save(update_fields=["password"])
                _blacklist_all_outstanding_tokens(user)
                logger.info("Password reset completed [user_id=%s]", user.id)

        # Raise only after the transaction commits, so failed attempts persist.
        if invalid_code_error is not None:
            raise invalid_code_error
        return user

class ChangePasswordService:
    @staticmethod
    @transaction.atomic
    def change_password(*, user: User, old_password: str, new_password: str) -> None:
        if not user.check_password(old_password):
            raise InvalidCredentialsError(message="Current password is incorrect.")

        user.set_password(new_password)
        user.save(update_fields=["password"])
        _blacklist_all_outstanding_tokens(user)
        logger.info("Password changed [user_id=%s]", user.id)
