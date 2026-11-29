import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.tasks.models import Task, TaskStatus

from .exceptions import (
    DailyLimitReachedError,
    MaxCompletionsReachedError,
    ProofAlreadySubmittedError,
    ProofNotAllowedForInstantCompletionError,
    ProofRequiredError,
    SubmissionAlreadyExistsError,
    SubmissionNotFoundError,
    SubmissionNotPendingError,
    TaskNotAvailableError,
)
from .models import ACTIVE_SUBMISSION_STATUSES, SubmissionStatus, TaskSubmission
from .signals import submission_approved, submission_rejected, submission_started

logger = logging.getLogger("guaranty")


class SubmissionService:
    @staticmethod
    def _today_range():
        now = timezone.now()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, start + timedelta(days=1)

    @classmethod
    @transaction.atomic
    def start_task(cls, *, user, task_id) -> TaskSubmission:
        try:
            # Row-locked so two requests racing to start the last available
            # slot on a near-full task can't both succeed.
            task = Task.objects.select_for_update().get(id=task_id)
        except Task.DoesNotExist:
            raise TaskNotAvailableError()

        if task.status != TaskStatus.ACTIVE or not task.is_within_window:
            raise TaskNotAvailableError()

        if TaskSubmission.objects.filter(task=task, user=user).exists():
            raise SubmissionAlreadyExistsError()

        if task.max_completions is not None:
            active_count = TaskSubmission.objects.filter(
                task=task, status__in=ACTIVE_SUBMISSION_STATUSES
            ).count()
            if active_count >= task.max_completions:
                raise MaxCompletionsReachedError()

        if task.daily_limit is not None:
            day_start, day_end = cls._today_range()
            today_count = TaskSubmission.objects.filter(
                task=task,
                status__in=ACTIVE_SUBMISSION_STATUSES,
                created_at__gte=day_start,
                created_at__lt=day_end,
            ).count()
            if today_count >= task.daily_limit:
                raise DailyLimitReachedError()

        submission = TaskSubmission.objects.create(task=task, user=user, status=SubmissionStatus.STARTED)
        logger.info("Task started [task_id=%s, user_id=%s]", task.id, user.id)
        submission_started.send(sender=cls, submission=submission)
        return submission

    @staticmethod
    def _get_own_submission(*, user, submission_id) -> TaskSubmission:
        try:
            return TaskSubmission.objects.select_for_update().get(id=submission_id, user=user)
        except TaskSubmission.DoesNotExist:
            raise SubmissionNotFoundError()

    @classmethod
    @transaction.atomic
    def submit_proof(
        cls,
        *,
        user,
        submission_id,
        proof_text: str = "",
        proof_url: str = "",
        proof_reference_id: str = "",
        proof_screenshot=None,
    ) -> TaskSubmission:
        submission = cls._get_own_submission(user=user, submission_id=submission_id)

        if submission.status != SubmissionStatus.STARTED:
            raise ProofAlreadySubmittedError()

        task = submission.task
        if task.proof_required and not any([proof_text, proof_url, proof_reference_id, proof_screenshot]):
            raise ProofRequiredError()

        submission.proof_text = proof_text
        submission.proof_url = proof_url
        submission.proof_reference_id = proof_reference_id
        if proof_screenshot is not None:
            submission.proof_screenshot = proof_screenshot
        submission.status = SubmissionStatus.PENDING
        submission.submitted_at = timezone.now()
        submission.save(
            update_fields=[
                "proof_text",
                "proof_url",
                "proof_reference_id",
                "proof_screenshot",
                "status",
                "submitted_at",
            ]
        )
        logger.info("Proof submitted [submission_id=%s]", submission.id)
        return submission

    @classmethod
    @transaction.atomic
    def complete_without_proof(cls, *, user, submission_id) -> TaskSubmission:
        submission = cls._get_own_submission(
            user=user,
            submission_id=submission_id,
        )

        if submission.status != SubmissionStatus.STARTED:
            raise ProofAlreadySubmittedError()

        if submission.task.proof_required:
            raise ProofNotAllowedForInstantCompletionError()

        now = timezone.now()
        submission.status = SubmissionStatus.APPROVED
        submission.submitted_at = now
        submission.reviewed_at = now
        submission.rejection_reason = ""
        submission.save(
            update_fields=[
                "status",
                "submitted_at",
                "reviewed_at",
                "rejection_reason",
            ]
        )

        logger.info(
            "Proofless task completed [submission_id=%s, user_id=%s]",
            submission.id,
            user.id,
        )

        submission_approved.send(sender=cls, submission=submission)
        return submission

    @staticmethod
    def _get_reviewable_submission(submission_id) -> TaskSubmission:
        try:
            return TaskSubmission.objects.select_for_update().get(id=submission_id)
        except TaskSubmission.DoesNotExist:
            raise SubmissionNotFoundError()

    @classmethod
    @transaction.atomic
    def mark_under_review(cls, *, submission_id, admin_user) -> TaskSubmission:
        submission = cls._get_reviewable_submission(submission_id)
        if submission.status != SubmissionStatus.PENDING:
            raise SubmissionNotPendingError()
        submission.status = SubmissionStatus.UNDER_REVIEW
        submission.save(update_fields=["status"])
        return submission

    @classmethod
    @transaction.atomic
    def approve(cls, *, submission_id, admin_user) -> TaskSubmission:
        submission = cls._get_reviewable_submission(submission_id)

        if submission.status not in (SubmissionStatus.PENDING, SubmissionStatus.UNDER_REVIEW):
            raise SubmissionNotPendingError()

        submission.status = SubmissionStatus.APPROVED
        submission.reviewed_at = timezone.now()
        submission.reviewed_by = admin_user
        submission.rejection_reason = ""
        submission.save(update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason"])
        logger.info("Submission approved [submission_id=%s, admin_id=%s]", submission.id, admin_user.id)

        # Reward creation belongs to Phase 4 (wallet); this signal is the
        # only coupling point. Because we're inside transaction.atomic(),
        # Django defers signal dispatch semantics are irrelevant here — the
        # signal fires synchronously, and the wallet receiver runs its own
        # atomic block, so either both the approval and the reward commit
        # together or the whole transaction rolls back.
        submission_approved.send(sender=cls, submission=submission)
        return submission

    @classmethod
    @transaction.atomic
    def reject(cls, *, submission_id, admin_user, reason: str) -> TaskSubmission:
        submission = cls._get_reviewable_submission(submission_id)

        if submission.status not in (SubmissionStatus.PENDING, SubmissionStatus.UNDER_REVIEW):
            raise SubmissionNotPendingError()

        submission.status = SubmissionStatus.REJECTED
        submission.reviewed_at = timezone.now()
        submission.reviewed_by = admin_user
        submission.rejection_reason = reason
        submission.save(update_fields=["status", "reviewed_at", "reviewed_by", "rejection_reason"])
        logger.info("Submission rejected [submission_id=%s, admin_id=%s]", submission.id, admin_user.id)
        submission_rejected.send(sender=cls, submission=submission)
        return submission
