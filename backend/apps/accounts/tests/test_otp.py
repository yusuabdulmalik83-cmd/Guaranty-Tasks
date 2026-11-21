import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerification
from apps.users.models import User, UserStatus

VALID_PASSWORD = "Str0ng-Passw0rd!"


def _register(client, email="jane@example.com"):
    return client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Jane Doe",
            "email": email,
            "password": VALID_PASSWORD,
            "confirm_password": VALID_PASSWORD,
        },
        format="json",
    )


def _issued_code(mock_bundle) -> str:
    return mock_bundle["otp"].delay.call_args[0][1]


@pytest.mark.django_db
def test_verify_email_with_correct_code_activates_user_and_returns_tokens(_no_real_email_delivery):
    client = APIClient()
    _register(client)
    code = _issued_code(_no_real_email_delivery)

    response = client.post(
        "/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": code}, format="json"
    )

    assert response.status_code == 200
    assert "access" in response.data and "refresh" in response.data
    user = User.objects.get(email="jane@example.com")
    assert user.is_email_verified is True
    assert user.status == UserStatus.ACTIVE


@pytest.mark.django_db
def test_verify_email_with_wrong_code_increments_attempts(_no_real_email_delivery):
    client = APIClient()
    _register(client)

    response = client.post(
        "/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": "000000"}, format="json"
    )
    assert response.status_code == 400
    verification = EmailVerification.objects.get(user__email="jane@example.com")
    assert verification.attempts == 1


@pytest.mark.django_db
def test_verify_email_locks_out_after_max_attempts(_no_real_email_delivery):
    client = APIClient()
    _register(client)

    for _ in range(5):
        client.post("/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": "000000"}, format="json")

    response = client.post(
        "/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": "000000"}, format="json"
    )
    assert response.status_code == 429
    assert response.data["error"]["code"] == "otp_attempts_exceeded"


@pytest.mark.django_db
def test_verify_email_expired_code_rejected(_no_real_email_delivery):
    client = APIClient()
    _register(client)
    verification = EmailVerification.objects.get(user__email="jane@example.com")
    verification.expires_at = timezone.now() - timezone.timedelta(minutes=1)
    verification.save(update_fields=["expires_at"])
    code = _issued_code(_no_real_email_delivery)

    response = client.post(
        "/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": code}, format="json"
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "otp_expired"


@pytest.mark.django_db
def test_verify_email_already_verified_rejected(_no_real_email_delivery):
    client = APIClient()
    _register(client)
    code = _issued_code(_no_real_email_delivery)
    client.post("/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": code}, format="json")

    response = client.post(
        "/api/v1/auth/verify-email/", {"email": "jane@example.com", "otp": code}, format="json"
    )
    assert response.status_code == 400
    assert response.data["error"]["code"] == "account_already_verified"


@pytest.mark.django_db
def test_resend_otp_respects_cooldown(_no_real_email_delivery):
    client = APIClient()
    _register(client)

    response = client.post("/api/v1/auth/resend-otp/", {"email": "jane@example.com"}, format="json")
    assert response.status_code == 429
    assert response.data["error"]["code"] == "otp_resend_cooldown"


@pytest.mark.django_db
def test_resend_otp_never_reveals_unknown_email(_no_real_email_delivery):
    client = APIClient()
    response = client.post("/api/v1/auth/resend-otp/", {"email": "nobody@example.com"}, format="json")
    assert response.status_code == 200
    assert "sent" in response.data["message"].lower()
