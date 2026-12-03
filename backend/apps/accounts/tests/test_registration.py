import pytest
from rest_framework.test import APIClient

from apps.users.models import User

VALID_PASSWORD = "Str0ng-Passw0rd!"


@pytest.mark.django_db
def test_register_creates_active_user_without_otp():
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
    assert user.is_email_verified is True
    assert user.status == "ACTIVE"


@pytest.mark.django_db
def test_register_rejects_duplicate_email():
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
def test_register_rejects_mismatched_passwords():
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
def test_register_with_valid_referral_code_links_referrer():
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
def test_register_with_invalid_referral_code_fails():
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
