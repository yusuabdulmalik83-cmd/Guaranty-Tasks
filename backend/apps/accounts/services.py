import logging

from django.db import transaction

from apps.users.models import User, UserStatus
from .exceptions import (
    AccountSuspendedError,
    InvalidCredentialsError,
    InvalidReferralCodeError,
)
from .signals import user_referred, user_registered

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
            is_email_verified=True,
            status=UserStatus.ACTIVE,
        )
        if referrer is not None:
            user_referred.send(sender=cls, referrer=referrer, referred_user=user)
        user_registered.send(sender=cls, user=user, ip_address=ip_address, user_agent=user_agent)
        logger.info("User registered [user_id=%s, referred=%s]", user.id, referrer is not None)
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
