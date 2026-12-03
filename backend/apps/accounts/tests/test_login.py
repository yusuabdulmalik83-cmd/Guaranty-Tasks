import pytest
from rest_framework.test import APIClient

from apps.users.models import User, UserStatus

VALID_PASSWORD = "Str0ng-Passw0rd!"


def _make_active_user(email="active@example.com"):
    user = User.objects.create_user(email=email, password=VALID_PASSWORD, full_name="Active User")
    user.is_email_verified = True
    user.status = UserStatus.ACTIVE
    user.save(update_fields=["is_email_verified", "status"])
    return user


@pytest.mark.django_db
def test_login_success_returns_access_and_refresh_tokens():
    _make_active_user()
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    assert response.status_code == 200
    assert "access" in response.data and "refresh" in response.data
    assert response.data["user"]["email"] == "active@example.com"


@pytest.mark.django_db
def test_login_wrong_password_rejected():
    _make_active_user()
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": "wrong-password"}, format="json"
    )
    assert response.status_code == 401


@pytest.mark.django_db
def test_login_after_registration_succeeds_without_otp():
    client = APIClient()
    register_response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Unverified",
            "email": "unverified@example.com",
            "password": VALID_PASSWORD,
            "confirm_password": VALID_PASSWORD,
        },
        format="json",
    )
    assert register_response.status_code == 201

    user = User.objects.get(email="unverified@example.com")
    assert user.is_email_verified is True
    assert user.status == UserStatus.ACTIVE

    response = client.post(
        "/api/v1/auth/login/",
        {"email": "unverified@example.com", "password": VALID_PASSWORD},
        format="json",
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_login_suspended_account_rejected():
    user = _make_active_user(email="suspended@example.com")
    user.status = UserStatus.SUSPENDED
    user.save(update_fields=["status"])

    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/", {"email": "suspended@example.com", "password": VALID_PASSWORD}, format="json"
    )
    assert response.status_code == 403
    assert response.data["error"]["code"] == "account_suspended"


@pytest.mark.django_db
def test_token_refresh_issues_new_access_token():
    _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    response = client.post("/api/v1/auth/token/refresh/", {"refresh": login.data["refresh"]}, format="json")
    assert response.status_code == 200
    assert "access" in response.data


@pytest.mark.django_db
def test_logout_blacklists_refresh_token():
    _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

    logout_response = client.post("/api/v1/auth/logout/", {"refresh": login.data["refresh"]}, format="json")
    assert logout_response.status_code == 205

    # The blacklisted refresh token can no longer be used to get a new access token.
    refresh_response = client.post(
        "/api/v1/auth/token/refresh/", {"refresh": login.data["refresh"]}, format="json"
    )
    assert refresh_response.status_code == 401


@pytest.mark.django_db
def test_me_endpoint_requires_authentication():
    client = APIClient()
    assert client.get("/api/v1/me/").status_code == 401


@pytest.mark.django_db
def test_me_endpoint_returns_profile_when_authenticated():
    _make_active_user()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/login/", {"email": "active@example.com", "password": VALID_PASSWORD}, format="json"
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    response = client.get("/api/v1/me/")
    assert response.status_code == 200
    assert response.data["email"] == "active@example.com"
