from django.contrib import admin

from .models import TaskSubmission


@admin.register(TaskSubmission)
class TaskSubmissionAdmin(admin.ModelAdmin):
    """Deliberately read-only. Approving/rejecting here would bypass
    SubmissionService — skipping the submission_approved signal (so no
    reward would be created) and the status-transition guards. Reviews
    belong in the API-driven admin workflow (Phase 10 frontend / Phase 8
    admin dashboard), not raw Django admin edits.
    """

    list_display = ("task", "user", "status", "submitted_at", "reviewed_at", "reviewed_by")
    list_filter = ("status",)
    search_fields = ("task__title", "user__email")
    readonly_fields = [f.name for f in TaskSubmission._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
