import pytest
from rest_framework.test import APIClient

from apps.core.testing import make_active_user
from apps.referrals.models import Referral, ReferralStatus

PASSWORD = "Str0ng-Passw0rd!"


@pytest.mark.django_db
def test_registering_with_a_valid_referral_code_creates_a_pending_referral():
    referrer = make_active_user("referrer@example.com")
    client = APIClient()

    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Referred User",
            "email": "referred@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
            "referral_code": referrer.referral_code,
        },
        format="json",
    )
    assert response.status_code == 201

    referral = Referral.objects.get(referrer=referrer)
    assert referral.referred_user.email == "referred@example.com"
    assert referral.status == ReferralStatus.PENDING


@pytest.mark.django_db
def test_registering_without_a_referral_code_creates_no_referral_record():
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Solo User",
            "email": "solo@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
        },
        format="json",
    )
    assert response.status_code == 201
    assert Referral.objects.count() == 0


@pytest.mark.django_db
def test_registering_with_an_invalid_referral_code_fails_and_creates_no_referral():
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "full_name": "Referred User",
            "email": "referred2@example.com",
            "password": PASSWORD,
            "confirm_password": PASSWORD,
            "referral_code": "NOTAREALCODE",
        },
        format="json",
    )
    assert response.status_code == 400
    assert Referral.objects.count() == 0
