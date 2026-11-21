import pytest
from rest_framework.test import APIClient

from apps.users.models import User

VALID_PASSWORD = "Str0ng-Passw0rd!"


@pytest.mark.django_db
def test_register_creates_pending_user_and_sends_otp(_no_real_email_delivery):
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Jane Doe",
            "email": "jane@example.com",
            "password": VALID_PASSWORD,
            "confirm_password": VALID_PASSWORD,
        },
        format="json",
    )

    assert response.status_code == 201
    user = User.objects.get(email="jane@example.com")
    assert user.is_email_verified is False
    assert _no_real_email_delivery["otp"].delay.called
    called_user_id, code = _no_real_email_delivery["otp"].delay.call_args[0]
    assert called_user_id == str(user.id)
    assert len(code) == 6 and code.isdigit()


@pytest.mark.django_db
def test_register_rejects_duplicate_email(_no_real_email_delivery):
    client = APIClient()
    payload = {
        "full_name": "Jane Doe",
        "email": "dup@example.com",
        "password": VALID_PASSWORD,
        "confirm_password": VALID_PASSWORD,
    }
    assert client.post("/api/v1/auth/register/", payload, format="json").status_code == 201
    response = client.post("/api/v1/auth/register/", payload, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_register_rejects_mismatched_passwords(_no_real_email_delivery):
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Jane Doe",
            "email": "jane2@example.com",
            "password": VALID_PASSWORD,
            "confirm_password": "something-else",
        },
        format="json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_register_with_valid_referral_code_links_referrer(_no_real_email_delivery):
    referrer = User.objects.create_user(email="ref@example.com", password=VALID_PASSWORD, full_name="Ref")
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Referred User",
            "email": "referred@example.com",
            "password": VALID_PASSWORD,
            "confirm_password": VALID_PASSWORD,
            "referral_code": referrer.referral_code,
        },
        format="json",
    )
    assert response.status_code == 201
    referred = User.objects.get(email="referred@example.com")
    assert referred.referred_by_id == referrer.id


@pytest.mark.django_db
def test_register_with_invalid_referral_code_fails(_no_real_email_delivery):
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Referred User",
            "email": "referred2@example.com",
            "password": VALID_PASSWORD,
            "confirm_password": VALID_PASSWORD,
            "referral_code": "NOTAREALCODE",
        },
        format="json",
    )
    assert response.status_code == 400
    assert not User.objects.filter(email="referred2@example.com").exists()
