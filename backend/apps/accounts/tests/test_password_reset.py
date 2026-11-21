import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.exceptions import ResetAttemptsExceededError
from apps.accounts.services import PasswordResetService
from apps.users.models import User, UserStatus

VALID_PASSWORD = "Str0ng-Passw0rd!"
NEW_PASSWORD = "Ev3n-Str0nger!"


def _make_active_user(email="active@example.com"):
    user = User.objects.create_user(email=email, password=VALID_PASSWORD, full_name="Active User")
    user.is_email_verified = True
    user.status = UserStatus.ACTIVE
    user.save(update_fields=["is_email_verified", "status"])
    return user


def _issued_reset_code(mock_bundle) -> str:
    return mock_bundle["reset"].delay.call_args[0][1]


@pytest.mark.django_db
def test_forgot_password_always_returns_generic_message(_no_real_email_delivery):
    _make_active_user()
    client = APIClient()

    known = client.post("/api/v1/auth/forgot-password/", {"email": "active@example.com"}, format="json")
    unknown = client.post("/api/v1/auth/forgot-password/", {"email": "nobody@example.com"}, format="json")

    assert known.status_code == 200 and unknown.status_code == 200
    assert known.data == unknown.data
    assert _no_real_email_delivery["reset"].delay.called


@pytest.mark.django_db
def test_reset_password_with_correct_code_succeeds_and_logs_in_with_new_password(_no_real_email_delivery):
    _make_active_user()
    client = APIClient()
    client.post("/api/v1/auth/forgot-password/", {"email": "active@example.com"}, format="json")
    code = _issued_reset_code(_no_real_email_delivery)

    response = client.post(
        "/api/v1/auth/reset-password/",
        {
            "email": "active@example.com",
            "code": code,
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 200

    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": NEW_PASSWORD}, format="json"
    )
    assert login.status_code == 200


@pytest.mark.django_db
def test_reset_password_wrong_code_rejected(_no_real_email_delivery):
    _make_active_user()
    client = APIClient()
    client.post("/api/v1/auth/forgot-password/", {"email": "active@example.com"}, format="json")

    response = client.post(
        "/api/v1/auth/reset-password/",
        {
            "email": "active@example.com",
            "code": "000000",
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "invalid_reset_code"


@pytest.mark.django_db
def test_reset_password_expired_code_rejected(_no_real_email_delivery):
    user = _make_active_user()
    PasswordResetService.request_reset(email=user.email)
    reset = user.password_resets.order_by("-created_at").first()
    reset.expires_at = timezone.now() - timezone.timedelta(minutes=1)
    reset.save(update_fields=["expires_at"])
    code = _issued_reset_code(_no_real_email_delivery)

    response = APIClient().post(
        "/api/v1/auth/reset-password/",
        {
            "email": user.email,
            "code": code,
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "reset_code_expired"


@pytest.mark.django_db
def test_reset_password_attempts_exceeded_at_service_layer(_no_real_email_delivery):
    user = _make_active_user()
    PasswordResetService.request_reset(email=user.email)

    for _ in range(5):
        with pytest.raises(Exception):
            PasswordResetService.confirm_reset(email=user.email, code="000000", new_password=NEW_PASSWORD)

    with pytest.raises(ResetAttemptsExceededError):
        PasswordResetService.confirm_reset(email=user.email, code="000000", new_password=NEW_PASSWORD)


@pytest.mark.django_db
def test_reset_password_invalidates_existing_sessions(_no_real_email_delivery):
    user = _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    old_refresh = login.data["refresh"]

    client.post("/api/v1/auth/forgot-password/", {"email": user.email}, format="json")
    code = _issued_reset_code(_no_real_email_delivery)
    client.post(
        "/api/v1/auth/reset-password/",
        {
            "email": user.email,
            "code": code,
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )

    refresh_attempt = client.post("/api/v1/auth/token/refresh/", {"refresh": old_refresh}, format="json")
    assert refresh_attempt.status_code == 401


@pytest.mark.django_db
def test_change_password_requires_correct_current_password():
    _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    response = client.post(
        "/api/v1/auth/change-password/",
        {
            "old_password": "wrong-current-password",
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 401
    assert response.data["error"]["code"] == "invalid_credentials"


@pytest.mark.django_db
def test_change_password_success_invalidates_old_sessions():
    _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    response = client.post(
        "/api/v1/auth/change-password/",
        {
            "old_password": VALID_PASSWORD,
            "new_password": NEW_PASSWORD,
            "confirm_new_password": NEW_PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 200

    refresh_attempt = APIClient().post(
        "/api/v1/auth/token/refresh/", {"refresh": login.data["refresh"]}, format="json"
    )
    assert refresh_attempt.status_code == 401

    new_login = APIClient().post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": NEW_PASSWORD}, format="json"
    )
    assert new_login.status_code == 200
