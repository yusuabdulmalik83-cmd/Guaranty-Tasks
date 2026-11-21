import threading
from decimal import Decimal

import pytest
from django.db import connections

from apps.core.testing import make_active_user
from apps.submissions.models import TaskSubmission
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus


@pytest.mark.django_db(transaction=True)
def test_concurrent_starts_never_exceed_max_completions():
    """The exact race the STARTED status and select_for_update() on the
    Task row exist to prevent (see apps/submissions/models.py and
    apps/submissions/services.py docstrings): many users starting a
    nearly-full task at the same instant must never all succeed.
    """
    task = Task.objects.create(
        title="Limited task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("1.00"),
        status=TaskStatus.ACTIVE,
        max_completions=1,
    )
    users = [make_active_user(f"racer{i}@example.com") for i in range(8)]
    outcomes = []

    def worker(user):
        try:
            SubmissionService.start_task(user=user, task_id=task.id)
            outcomes.append("success")
        except Exception as exc:
            outcomes.append(type(exc).__name__)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(u,)) for u in users]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert outcomes.count("success") == 1
    assert outcomes.count("MaxCompletionsReachedError") == 7
    assert TaskSubmission.objects.filter(task=task).count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_starts_on_the_same_task_by_the_same_user_only_succeed_once():
    """A user double-clicking "start" (or a retried request) should never
    create two submissions for the same task — enforced by both the
    service-layer check and the database UniqueConstraint as a backstop.
    """
    task = Task.objects.create(
        title="Any task",
        description="d",
        category=TaskCategory.OTHER,
        reward_amount=Decimal("1.00"),
        status=TaskStatus.ACTIVE,
    )
    user = make_active_user()
    outcomes = []

    def worker():
        try:
            SubmissionService.start_task(user=user, task_id=task.id)
            outcomes.append("success")
        except Exception as exc:
            outcomes.append(type(exc).__name__)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert outcomes.count("success") == 1
    assert TaskSubmission.objects.filter(task=task, user=user).count() == 1
