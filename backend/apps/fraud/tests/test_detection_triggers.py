from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.fraud.models import Device, LoginAttempt, SecurityEvent, SecurityEventType
from apps.fraud.services import FraudService
from apps.submissions.services import SubmissionService
from apps.tasks.models import Task, TaskCategory, TaskStatus
from apps.users.models import AdminRole, User
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService
from apps.withdrawals.services import WithdrawalService

PASSWORD = "Str0ng-Passw0rd!"


@pytest.mark.django_db
def test_failed_logins_are_logged_and_flagged_after_threshold(settings):
    settings.FRAUD_LOGIN_FAILURE_THRESHOLD = 3
    make_active_user("victim@example.com")
    client = APIClient()

    for _ in range(3):
        client.post("/api/v1/auth/login/", {"email": "victim@example.com", "password": "wrong"}, format="json")

    assert LoginAttempt.objects.filter(email="victim@example.com", was_successful=False).count() == 3
    assert SecurityEvent.objects.filter(event_type=SecurityEventType.MULTIPLE_FAILED_LOGINS).exists()


@pytest.mark.django_db
def test_successful_login_records_attempt_and_tracks_device():
    user = make_active_user()
    client = APIClient()

    response = client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")
    assert response.status_code == 200

    assert LoginAttempt.objects.filter(user=user, was_successful=True).exists()
    assert Device.objects.filter(user=user).count() == 1
    assert SecurityEvent.objects.filter(user=user, event_type=SecurityEventType.NEW_DEVICE_LOGIN).exists()


@pytest.mark.django_db
def test_second_login_from_same_device_does_not_flag_again():
    user = make_active_user()
    client = APIClient()
    client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")
    client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")

    assert Device.objects.filter(user=user).count() == 1
    device = Device.objects.get(user=user)
    assert device.login_count == 2
    assert SecurityEvent.objects.filter(user=user, event_type=SecurityEventType.NEW_DEVICE_LOGIN).count() == 1


@pytest.mark.django_db
def test_rapid_account_creation_from_same_ip_is_flagged(settings, _no_real_email_delivery):
    settings.FRAUD_REGISTRATION_VELOCITY_THRESHOLD = 2
    client = APIClient()

    for i in range(2):
        client.post(
            "/api/v1/auth/register/",
            {
                "full_name": "User",
                "email": f"user{i}@example.com",
                "password": PASSWORD,
                "confirm_password": PASSWORD,
            },
            format="json",
        )

    # Django's test client defaults REMOTE_ADDR to 127.0.0.1 for every
    # request, so both registrations share an IP — exactly the pattern
    # this check exists to catch.
    assert User.objects.filter(registration_ip="127.0.0.1").count() == 2
    assert SecurityEvent.objects.filter(event_type=SecurityEventType.RAPID_ACCOUNT_CREATION).exists()


@pytest.mark.django_db
def test_high_submission_velocity_is_flagged(settings):
    settings.FRAUD_SUBMISSION_VELOCITY_THRESHOLD = 3
    user = make_active_user()
    tasks = [
        Task.objects.create(
            title=f"Task {i}",
            description="d",
            category=TaskCategory.OTHER,
            reward_amount=Decimal("1.00"),
            status=TaskStatus.ACTIVE,
        )
        for i in range(3)
    ]
    for task in tasks:
        SubmissionService.start_task(user=user, task_id=task.id)

    assert SecurityEvent.objects.filter(user=user, event_type=SecurityEventType.HIGH_SUBMISSION_VELOCITY).exists()


@pytest.mark.django_db
def test_suspicious_withdrawal_pattern_is_flagged(settings):
    settings.FRAUD_WITHDRAWAL_VELOCITY_THRESHOLD = 2
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("100.00"))

    for _ in range(2):
        WithdrawalService.request_withdrawal(
            user=user,
            amount=Decimal("10.00"),
            destination_type="PAYPAL",
            destination_details={"paypal_email": "x@example.com"},
        )

    assert SecurityEvent.objects.filter(
        user=user, event_type=SecurityEventType.SUSPICIOUS_WITHDRAWAL_PATTERN
    ).exists()


@pytest.mark.django_db
def test_referral_from_same_ip_as_referrer_is_flagged(_no_real_email_delivery):
    referrer = make_active_user("referrer@example.com")
    referrer.registration_ip = "203.0.113.5"
    referrer.save(update_fields=["registration_ip"])

    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Referred",
            "email": "referred@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
            "referral_code": referrer.referral_code,
        },
        format="json",
        REMOTE_ADDR="203.0.113.5",
    )
    assert response.status_code == 201

    referred = User.objects.get(email="referred@example.com")
    assert referred.registration_ip == "203.0.113.5"
    assert SecurityEvent.objects.filter(
        user=referrer, event_type=SecurityEventType.SUSPICIOUS_REFERRAL_PATTERN
    ).exists()


@pytest.mark.django_db
def test_admin_can_list_and_resolve_security_events():
    user = make_active_user()
    admin = make_admin_user(role=AdminRole.MODERATOR)

    event = FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=10, description="test")

    client = auth_client(APIClient(), admin)
    list_response = client.get("/api/v1/admin/fraud/events/")
    assert list_response.status_code == 200
    assert list_response.data["count"] >= 1

    resolve_response = client.post(
        f"/api/v1/admin/fraud/events/{event.id}/resolve/", {"notes": "reviewed"}, format="json"
    )
    assert resolve_response.status_code == 200
    assert resolve_response.data["resolved"] is True


@pytest.mark.django_db
def test_non_admin_cannot_access_fraud_endpoints():
    user = make_active_user()
    client = auth_client(APIClient(), user)
    response = client.get("/api/v1/admin/fraud/events/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_risk_profile_endpoint():
    user = make_active_user()
    admin = make_admin_user(role=AdminRole.MODERATOR)
    FraudService.record_event(user=user, event_type=SecurityEventType.OTHER, points=45, description="x")

    client = auth_client(APIClient(), admin)
    response = client.get(f"/api/v1/admin/fraud/users/{user.id}/risk/")
    assert response.status_code == 200
    assert response.data["risk_score"] == 45
    assert response.data["risk_level"] == "REVIEW"
