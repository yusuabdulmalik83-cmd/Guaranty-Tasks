from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class EmailVerification(BaseModel):
    """A single issued OTP for email verification.

    Only the HMAC hash of the code is stored (see apps.core.crypto.hash_secret) —
    the plaintext code exists only in memory long enough to be emailed, and is
    never written to the database or to logs.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_verifications"
    )
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = "email_verifications"
        indexes = [models.Index(fields=["user", "is_used"])]

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    @property
    def attempts_exceeded(self) -> bool:
        return self.attempts >= self.max_attempts


class PasswordReset(BaseModel):
    """A single issued password-reset code. Same hashing/expiry approach as
    EmailVerification — kept as a separate model since the two have
    different lifecycle rules (e.g. reset invalidates all sessions on use).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="password_resets"
    )
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_used = models.BooleanField(default=False)

    class Meta:
        db_table = "password_resets"
        indexes = [models.Index(fields=["user", "is_used"])]

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    @property
    def attempts_exceeded(self) -> bool:
        return self.attempts >= self.max_attempts
