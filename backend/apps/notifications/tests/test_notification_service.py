from unittest.mock import patch

import pytest

from apps.core.testing import make_active_user
from apps.notifications.exceptions import NotificationNotFoundError
from apps.notifications.models import Notification, NotificationType
from apps.notifications.services import NotificationService


@pytest.mark.django_db
def test_notify_creates_an_in_app_notification():
    user = make_active_user()
    notification = NotificationService.notify(
        user=user,
        notification_type=NotificationType.SYSTEM_ANNOUNCEMENT,
        title="Hello",
        message="World",
        send_email=False,
    )
    assert notification.user_id == user.id
    assert notification.is_read is False
    assert Notification.objects.filter(user=user).count() == 1


@pytest.mark.django_db
def test_mark_read_sets_is_read_and_timestamp():
    user = make_active_user()
    notification = NotificationService.notify(
        user=user, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )
    updated = NotificationService.mark_read(notification_id=notification.id, user=user)
    assert updated.is_read is True
    assert updated.read_at is not None


@pytest.mark.django_db
def test_mark_read_is_idempotent_and_scoped_to_owner():
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    notification = NotificationService.notify(
        user=owner, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )

    with pytest.raises(NotificationNotFoundError):
        NotificationService.mark_read(notification_id=notification.id, user=other)

    NotificationService.mark_read(notification_id=notification.id, user=owner)
    twice = NotificationService.mark_read(notification_id=notification.id, user=owner)
    assert twice.is_read is True


@pytest.mark.django_db
def test_mark_all_read_only_affects_the_requesting_user():
    owner = make_active_user("owner@example.com")
    other = make_active_user("other@example.com")
    for _ in range(3):
        NotificationService.notify(
            user=owner, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
        )
    NotificationService.notify(
        user=other, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m", send_email=False
    )

    count = NotificationService.mark_all_read(user=owner)
    assert count == 3
    assert Notification.objects.filter(user=other, is_read=True).count() == 0


@pytest.mark.django_db
def test_broadcast_creates_one_notification_per_recipient():
    users = [make_active_user(f"user{i}@example.com") for i in range(3)]
    from apps.users.models import User

    count = NotificationService.broadcast(
        notification_type=NotificationType.SYSTEM_ANNOUNCEMENT,
        title="Announcement",
        message="Hello everyone",
        user_queryset=User.objects.filter(id__in=[u.id for u in users]),
        send_email=False,
    )
    assert count == 3
    assert Notification.objects.filter(notification_type=NotificationType.SYSTEM_ANNOUNCEMENT).count() == 3


@pytest.mark.django_db
def test_update_preference_toggles_email_enabled():
    user = make_active_user()
    preference = NotificationService.update_preference(user=user, email_enabled=False)
    assert preference.email_enabled is False
    assert NotificationService.get_or_create_preference(user).email_enabled is False


@pytest.mark.django_db
def test_email_task_enqueued_on_commit_when_preference_enabled(django_capture_on_commit_callbacks):
    user = make_active_user()
    with patch("apps.notifications.services.send_notification_email") as mock_task:
        with django_capture_on_commit_callbacks(execute=True):
            NotificationService.notify(
                user=user, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m"
            )
        mock_task.delay.assert_called_once()


@pytest.mark.django_db
def test_email_task_not_enqueued_when_preference_disabled(django_capture_on_commit_callbacks):
    user = make_active_user()
    NotificationService.update_preference(user=user, email_enabled=False)

    with patch("apps.notifications.services.send_notification_email") as mock_task:
        with django_capture_on_commit_callbacks(execute=True):
            NotificationService.notify(
                user=user, notification_type=NotificationType.SYSTEM_ANNOUNCEMENT, title="t", message="m"
            )
        mock_task.delay.assert_not_called()
