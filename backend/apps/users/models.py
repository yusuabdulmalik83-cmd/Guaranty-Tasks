import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class UserStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    PENDING_VERIFICATION = "PENDING_VERIFICATION", "Pending Verification"


class AdminRole(models.TextChoices):
    """Server-side RBAC roles (enforced in permission classes in Phase 8).

    Regular end users have admin_role = NULL. This field is never trusted
    from client input — it is only ever set by another admin action, which
    itself is authorized and audit-logged.
    """

    SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
    ADMIN = "ADMIN", "Admin"
    MODERATOR = "MODERATOR", "Moderator"
    FINANCE = "FINANCE", "Finance"
    SUPPORT = "SUPPORT", "Support"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("admin_role", AdminRole.SUPER_ADMIN)
        extra_fields.setdefault("is_email_verified", True)
        extra_fields.setdefault("status", UserStatus.ACTIVE)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


def generate_referral_code() -> str:
    return uuid.uuid4().hex[:8].upper()


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model. Email is the login identifier (no username field).

    Kept intentionally lean: verification state, wallet, submissions, etc.
    live in their own apps (EmailVerification, Wallet, TaskSubmission, ...)
    to keep this model focused and avoid circular app dependencies.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True, db_index=True)

    is_email_verified = models.BooleanField(default=False)
    status = models.CharField(
        max_length=25, choices=UserStatus.choices, default=UserStatus.PENDING_VERIFICATION
    )

    # Server-controlled RBAC — never set from user-facing serializers.
    admin_role = models.CharField(
        max_length=20, choices=AdminRole.choices, null=True, blank=True
    )

    referral_code = models.CharField(
        max_length=12, unique=True, default=generate_referral_code, db_index=True
    )
    referred_by = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="referrals",
    )

    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)  # Django auth plumbing; business status lives in `status`

    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    # Phase 7 (fraud & security): the IP a user registered from, used to
    # detect rapid multi-account creation from one source. `risk_score` is
    # a cached, server-only running total maintained exclusively by
    # apps.fraud.services.FraudService — nothing else should ever write to
    # it directly, same discipline as Wallet.balance.
    registration_ip = models.GenericIPAddressField(null=True, blank=True)
    risk_score = models.PositiveSmallIntegerField(default=0)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["admin_role"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=~(models.Q(referred_by=models.F("id"))),
                name="user_cannot_refer_self",
            ),
            models.CheckConstraint(
                check=models.Q(risk_score__gte=0) & models.Q(risk_score__lte=100),
                name="user_risk_score_in_range",
            ),
        ]

    def __str__(self):
        return self.email

    @property
    def is_admin(self) -> bool:
        return self.admin_role is not None

    @property
    def is_suspended(self) -> bool:
        return self.status == UserStatus.SUSPENDED

    @property
    def risk_level(self) -> str:
        # Local import: keeps apps.users from depending on the rest of
        # apps.fraud (models, services, signal receivers) — just this one
        # pure function — and avoids any chance of a circular import, since
        # apps.fraud.services imports User at module level.
        from apps.fraud.risk import risk_level_for_score

        return risk_level_for_score(self.risk_score)
