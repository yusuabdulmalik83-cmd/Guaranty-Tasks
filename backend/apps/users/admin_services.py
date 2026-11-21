import logging

from django.db import transaction

from .exceptions import UserAdminActionNotAllowedError, UserNotFoundError
from .models import User, UserStatus

logger = logging.getLogger("guaranty")


class UserAdminService:
    @staticmethod
    def _get_locked(user_id) -> User:
        try:
            return User.objects.select_for_update().get(id=user_id)
        except User.DoesNotExist:
            raise UserNotFoundError()

    @classmethod
    @transaction.atomic
    def suspend(cls, *, target_user_id, admin_user, reason: str) -> User:
        if str(target_user_id) == str(admin_user.id):
            raise UserAdminActionNotAllowedError(message="You cannot suspend your own account.")

        user = cls._get_locked(target_user_id)
        if user.status == UserStatus.SUSPENDED:
            return user  # idempotent

        user.status = UserStatus.SUSPENDED
        user.save(update_fields=["status"])
        logger.info("User suspended [user_id=%s, admin_id=%s, reason=%s]", user.id, admin_user.id, reason)
        return user

    @classmethod
    @transaction.atomic
    def reactivate(cls, *, target_user_id, admin_user) -> User:
        user = cls._get_locked(target_user_id)
        if user.status != UserStatus.SUSPENDED:
            return user  # idempotent — nothing to reactivate

        user.status = UserStatus.ACTIVE if user.is_email_verified else UserStatus.PENDING_VERIFICATION
        user.save(update_fields=["status"])
        logger.info("User reactivated [user_id=%s, admin_id=%s]", user.id, admin_user.id)
        return user

    @classmethod
    @transaction.atomic
    def assign_role(cls, *, target_user_id, admin_role, admin_user) -> User:
        if str(target_user_id) == str(admin_user.id):
            raise UserAdminActionNotAllowedError(message="You cannot change your own admin role.")

        user = cls._get_locked(target_user_id)
        user.admin_role = admin_role
        user.is_staff = admin_role is not None
        user.save(update_fields=["admin_role", "is_staff"])
        logger.info("Admin role changed [user_id=%s, new_role=%s, admin_id=%s]", user.id, admin_role, admin_user.id)
        return user
