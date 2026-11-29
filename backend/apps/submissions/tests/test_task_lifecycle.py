from unittest.mock import MagicMock

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole
from apps.submissions.exceptions import (
    DailyLimitReachedError,
    MaxCompletionsReachedError,
    ProofNotAllowedForInstantCompletionError,
    ProofRequiredError,
    SubmissionAlreadyExistsError,
)
from apps.submissions.models import SubmissionStatus, TaskSubmission
from apps.submissions.services import SubmissionService
from apps.submissions.signals import submission_approved
from apps.tasks.models import Task, TaskCategory, TaskStatus

REWARD = "1.00"


def _make_task(**overrides):
    defaults = dict(
        title="Visit our website",
        description="Visit and browse for 30 seconds.",
        category=TaskCategory.WEBSITE_VISIT,
        reward_amount=REWARD,
        status=TaskStatus.ACTIVE,
        proof_required=True,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_start_task_creates_submission_via_api():
    task = _make_task()
    client = auth_client(APIClient(), make_active_user())

    response = client.post(f"/api/v1/tasks/{task.id}/start/")
    assert response.status_code == 201
    assert response.data["status"] == SubmissionStatus.STARTED
    assert TaskSubmission.objects.filter(task=task).count() == 1


@pytest.mark.django_db
def test_cannot_start_the_same_task_twice():
    task = _make_task()
    user = make_active_user()
    SubmissionService.start_task(user=user, task_id=task.id)

    with pytest.raises(SubmissionAlreadyExistsError):
        SubmissionService.start_task(user=user, task_id=task.id)


@pytest.mark.django_db
def test_max_completions_enforced():
    task = _make_task(max_completions=1)
    SubmissionService.start_task(user=make_active_user("a@example.com"), task_id=task.id)

    with pytest.raises(MaxCompletionsReachedError):
        SubmissionService.start_task(user=make_active_user("b@example.com"), task_id=task.id)


@pytest.mark.django_db
def test_daily_limit_enforced():
    task = _make_task(daily_limit=1)
    SubmissionService.start_task(user=make_active_user("a@example.com"), task_id=task.id)

    with pytest.raises(DailyLimitReachedError):
        SubmissionService.start_task(user=make_active_user("b@example.com"), task_id=task.id)


@pytest.mark.django_db
def test_rejected_submission_does_not_count_toward_limit():
    task = _make_task(max_completions=1)
    first_user = make_active_user("a@example.com")
    admin = make_admin_user()

    submission = SubmissionService.start_task(user=first_user, task_id=task.id)
    SubmissionService.submit_proof(user=first_user, submission_id=submission.id, proof_text="done")
    SubmissionService.reject(submission_id=submission.id, admin_user=admin, reason="Not valid")

    # The rejected attempt freed up the slot for someone else.
    second_submission = SubmissionService.start_task(user=make_active_user("b@example.com"), task_id=task.id)
    assert second_submission.status == SubmissionStatus.STARTED


@pytest.mark.django_db
def test_submit_proof_requires_proof_when_task_requires_it():
    task = _make_task(proof_required=True)
    user = make_active_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)

    with pytest.raises(ProofRequiredError):
        SubmissionService.submit_proof(user=user, submission_id=submission.id)


@pytest.mark.django_db
def test_submit_proof_moves_status_to_pending():
    task = _make_task(proof_required=True)
    user = make_active_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)

    updated = SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_url="https://example.com/proof")
    assert updated.status == SubmissionStatus.PENDING
    assert updated.submitted_at is not None


@pytest.mark.django_db
def test_approve_fires_submission_approved_signal():
    task = _make_task()
    user = make_active_user()
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    receiver = MagicMock()
    submission_approved.connect(receiver)
    try:
        approved = SubmissionService.approve(submission_id=submission.id, admin_user=admin)
    finally:
        submission_approved.disconnect(receiver)

    assert approved.status == SubmissionStatus.APPROVED
    assert approved.reviewed_by_id == admin.id
    receiver.assert_called_once()
    assert receiver.call_args.kwargs["submission"].id == submission.id


@pytest.mark.django_db
def test_reject_requires_reason_via_api():
    task = _make_task()
    user = make_active_user()
    admin = make_admin_user(role=AdminRole.MODERATOR)
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    client = auth_client(APIClient(), admin)
    response = client.post(f"/api/v1/admin/submissions/{submission.id}/reject/", {}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_reject_via_api_sets_reason_and_status():
    task = _make_task()
    user = make_active_user()
    admin = make_admin_user(role=AdminRole.MODERATOR)
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    client = auth_client(APIClient(), admin)
    response = client.post(
        f"/api/v1/admin/submissions/{submission.id}/reject/", {"reason": "Screenshot doesn't match"}, format="json"
    )
    assert response.status_code == 200
    assert response.data["status"] == SubmissionStatus.REJECTED
    assert response.data["rejection_reason"] == "Screenshot doesn't match"


@pytest.mark.django_db
def test_non_admin_cannot_approve_submissions():
    task = _make_task()
    user = make_active_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)
    SubmissionService.submit_proof(user=user, submission_id=submission.id, proof_text="done")

    client = auth_client(APIClient(), make_active_user("other@example.com"))
    response = client.post(f"/api/v1/admin/submissions/{submission.id}/approve/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_cannot_approve_a_submission_still_in_started_state():
    task = _make_task()
    user = make_active_user()
    admin = make_admin_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)

    with pytest.raises(Exception):
        SubmissionService.approve(submission_id=submission.id, admin_user=admin)


@pytest.mark.django_db
def test_user_can_only_see_own_submissions():
    task = _make_task()
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    SubmissionService.start_task(user=owner, task_id=task.id)

    client = auth_client(APIClient(), other)
    response = client.get("/api/v1/submissions/")
    assert response.status_code == 200
    assert response.data["count"] == 0

@pytest.mark.django_db
def test_proofless_task_can_be_completed_via_api():
    task = _make_task(proof_required=False)
    user = make_active_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)

    client = auth_client(APIClient(), user)
    response = client.post(
        f"/api/v1/submissions/{submission.id}/complete/"
    )

    assert response.status_code == 200
    assert response.data["status"] == SubmissionStatus.APPROVED
    assert response.data["submitted_at"] is not None
    assert response.data["reviewed_at"] is not None


@pytest.mark.django_db
def test_task_requiring_proof_cannot_be_completed_instantly():
    task = _make_task(proof_required=True)
    user = make_active_user()
    submission = SubmissionService.start_task(user=user, task_id=task.id)

    with pytest.raises(ProofNotAllowedForInstantCompletionError):
        SubmissionService.complete_without_proof(
            user=user,
            submission_id=submission.id,
        )

    submission.refresh_from_db()
    assert submission.status == SubmissionStatus.STARTED


@pytest.mark.django_db
def test_user_cannot_instantly_complete_another_users_submission():
    task = _make_task(proof_required=False)
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    submission = SubmissionService.start_task(user=owner, task_id=task.id)

    client = auth_client(APIClient(), other)
    response = client.post(
        f"/api/v1/submissions/{submission.id}/complete/"
    )

    assert response.status_code == 404
    submission.refresh_from_db()
    assert submission.status == SubmissionStatus.STARTED
