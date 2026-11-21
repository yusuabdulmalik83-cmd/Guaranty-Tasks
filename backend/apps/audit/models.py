from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class AuditLog(BaseModel):
    """One row per recorded admin action. Immutable, same discipline as
    WalletTransaction — an audit trail that can be edited after the fact
    isn't an audit trail. `actor` is nullable (SET_NULL) so a deleted
    user's historical actions remain on record even though there's no
    live account to attribute them to anymore.

    `target_type`/`target_id` are a loose, string-based reference
    (e.g. target_type="withdrawal", target_id=str(withdrawal.id)) rather
    than a GenericForeignKey — audit logs need to survive even if the
    referenced object is later deleted, and a plain string can never
    raise a lookup error when rendering history.
    """

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs"
    )
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=50, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "audit_logs"
        indexes = [
            models.Index(fields=["actor", "created_at"]),
            models.Index(fields=["action"]),
            models.Index(fields=["target_type", "target_id"]),
        ]

    def __str__(self):
        return f"{self.actor_id}: {self.action} ({self.target_type}:{self.target_id})"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("AuditLog records are immutable and cannot be modified after creation.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("AuditLog records are immutable and cannot be deleted.")
