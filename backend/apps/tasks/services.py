from django.db import models
from django.utils import timezone

from .models import Task, TaskStatus


class TaskQueryService:
    @staticmethod
    def available_tasks_queryset():
        """Tasks a regular user is allowed to see and start: ACTIVE status
        and within its start/end window (if any is set). Slot/limit
        exhaustion is *not* filtered here — that's checked (with locking)
        at start-time in SubmissionService, since availability can change
        between listing and starting and only the start-time check is safe
        against races.
        """
        now = timezone.now()
        return (
            Task.objects.filter(status=TaskStatus.ACTIVE)
            .filter(models.Q(starts_at__isnull=True) | models.Q(starts_at__lte=now))
            .filter(models.Q(ends_at__isnull=True) | models.Q(ends_at__gte=now))
            .order_by("-created_at", "-id")
        )
