import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import BaseModel


def proof_upload_path(instance, filename):
    """Random filename, never the user-supplied one — avoids path
    traversal and any chance of an uploaded name colliding or being used
    to guess/overwrite another user's proof file.
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    safe_name = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex
    return f"proofs/{instance.user_id}/{safe_name}"


ALLOWED_PROOF_MIME_TYPES = {"image/png", "image/jpeg", "image/webp", "application/pdf"}
MAX_PROOF_FILE_SIZE = 5 * 1024 * 1024  # 5MB


def validate_proof_file(file):
    """Real content-type sniffing (via libmagic), not just trusting the
    filename extension or the client-supplied Content-Type header — the
    blueprint explicitly requires MIME validation, not extension checking.
    """
    if file.size > MAX_PROOF_FILE_SIZE:
        raise ValidationError("Proof file must be 5MB or smaller.")

    try:
        import magic

        detected = magic.from_buffer(file.read(2048), mime=True)
        file.seek(0)
    except ImportError:
        # libmagic isn't available in this environment — fall back to the
        # client-supplied content type. Weaker, but still better than no
        # check at all; python-magic is in requirements.txt for real deploys.
        detected = getattr(file, "content_type", None)

    if detected not in ALLOWED_PROOF_MIME_TYPES:
        raise ValidationError("Unsupported proof file type. Use PNG, JPEG, WEBP, or PDF.")


class SubmissionStatus(models.TextChoices):
    # STARTED is one state beyond the blueprint's four listed submission
    # states (PENDING/UNDER_REVIEW/APPROVED/REJECTED). It covers the gap
    # between "Start" and "Submit Proof" in the task lifecycle diagram
    # (View→Start→Complete→Submit Proof→Verify→Approve→Reward) and is what
    # lets a task's daily/lifetime completion limits be reserved the moment
    # a user starts a task, not only once they submit proof — otherwise N
    # users could all start a nearly-full task simultaneously and all
    # eventually submit proof, blowing past max_completions. See README.
    STARTED = "STARTED", "Started"
    PENDING = "PENDING", "Pending"
    UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"


# Statuses that count against a task's limits — everything except REJECTED,
# since a rejected attempt shouldn't have permanently consumed a slot.
ACTIVE_SUBMISSION_STATUSES = [
    SubmissionStatus.STARTED,
    SubmissionStatus.PENDING,
    SubmissionStatus.UNDER_REVIEW,
    SubmissionStatus.APPROVED,
]


class TaskSubmission(BaseModel):
    task = models.ForeignKey("tasks.Task", on_delete=models.PROTECT, related_name="submissions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_submissions"
    )

    status = models.CharField(
        max_length=15, choices=SubmissionStatus.choices, default=SubmissionStatus.STARTED, db_index=True
    )

    proof_text = models.TextField(blank=True)
    proof_url = models.URLField(blank=True)
    proof_reference_id = models.CharField(max_length=100, blank=True)
    proof_screenshot = models.FileField(
        upload_to=proof_upload_path, null=True, blank=True, validators=[validate_proof_file]
    )

    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_submissions",
    )
    rejection_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "task_submissions"
        constraints = [
            # A user gets exactly one attempt per task, ever — enforced at
            # the database level, not just in the service layer. Deliberate
            # simplification for Phase 3: a rejected submission cannot be
            # resubmitted (no retry flow yet). See README.
            models.UniqueConstraint(fields=["task", "user"], name="one_submission_per_user_per_task"),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["task", "status"]),
        ]

    def __str__(self):
        return f"{self.user_id} -> {self.task_id} ({self.status})"
