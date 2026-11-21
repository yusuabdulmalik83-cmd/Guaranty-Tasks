import uuid

from django.db import models


class UUIDModel(models.Model):
    """Abstract base giving every domain model a UUID primary key.

    UUID keys are used for anything user-facing or referenced across
    service boundaries (tasks, submissions, wallet transactions, withdrawals)
    so IDs never leak sequential/enumerable information.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    """Abstract base adding created/updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimeStampedModel):
    class Meta:
        abstract = True


class SystemSetting(BaseModel):
    """A generic admin-configurable key/value store — for values that
    should be changeable without a deploy (e.g. a maintenance-mode flag,
    a feature toggle, a support contact email) but don't warrant their own
    dedicated model/field. Deliberately NOT used for anything already
    modeled properly elsewhere (task limits live on Task, fraud thresholds
    live in Django settings/env vars) — this is for genuinely ad hoc,
    admin-editable values only.

    `value` is stored as text; callers are responsible for parsing it to
    whatever type they expect. Kept intentionally simple rather than a
    typed-value system, since the blueprint doesn't specify particular
    settings this needs to hold yet.
    """

    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    description = models.CharField(max_length=255, blank=True)
    updated_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        db_table = "system_settings"

    def __str__(self):
        return f"{self.key}={self.value!r}"
