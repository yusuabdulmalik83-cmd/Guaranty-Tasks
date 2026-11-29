from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.tasks.models import Task, TaskCategory, TaskStatus, VerificationMethod

REWARD = "1.00"


def _make_task(**overrides):
    defaults = dict(
        title="Follow us on social media",
        description="Follow and like our page.",
        category=TaskCategory.SOCIAL_MEDIA,
        reward_amount=REWARD,
        status=TaskStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Task.objects.create(**defaults)


@pytest.mark.django_db
def test_only_active_within_window_tasks_are_listed():
    _make_task(title="Active task", status=TaskStatus.ACTIVE)
    _make_task(title="Draft task", status=TaskStatus.DRAFT)
    _make_task(title="Paused task", status=TaskStatus.PAUSED)
    _make_task(
        title="Not started yet",
        status=TaskStatus.ACTIVE,
        starts_at=timezone.now() + timedelta(days=1),
    )
    _make_task(
        title="Already ended",
        status=TaskStatus.ACTIVE,
        ends_at=timezone.now() - timedelta(days=1),
    )

    client = auth_client(APIClient(), make_active_user())
    response = client.get("/api/v1/tasks/")

    assert response.status_code == 200
    titles = {t["title"] for t in response.data["results"]}
    assert titles == {"Active task"}


@pytest.mark.django_db
def test_task_list_requires_active_verified_account():
    from apps.users.models import User

    unverified = User.objects.create_user(email="pending@example.com", password="x", full_name="Pending")
    client = auth_client(APIClient(), unverified)
    response = client.get("/api/v1/tasks/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_non_admin_cannot_create_task():
    client = auth_client(APIClient(), make_active_user())
    response = client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "New task",
            "description": "desc",
            "category": TaskCategory.OTHER,
            "reward_amount": REWARD,
        },
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_can_create_task():
    client = auth_client(APIClient(), make_admin_user())
    response = client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "New task",
            "description": "desc",
            "category": TaskCategory.OTHER,
            "reward_amount": REWARD,
        },
        format="json",
    )
    assert response.status_code == 201
    assert Task.objects.filter(title="New task").exists()


@pytest.mark.django_db
def test_admin_task_creation_rejects_external_api_verification():
    client = auth_client(APIClient(), make_admin_user())
    response = client.post(
        "/api/v1/admin/tasks/",
        {
            "title": "New task",
            "description": "desc",
            "category": TaskCategory.OTHER,
            "reward_amount": REWARD,
            "verification_method": VerificationMethod.EXTERNAL_API,
        },
        format="json",
    )
    assert response.status_code == 400
    assert "verification_method" in response.data["error"]["message"]
