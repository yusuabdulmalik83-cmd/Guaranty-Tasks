from unittest.mock import patch
"""
A data-driven sweep rather than one test per endpoint. The value here
isn't in any single assertion (each of these is basically already implied
by that app's own tests) — it's in having ONE place that lists every
protected GET endpoint in the system, so adding a new endpoint and
forgetting its permission_classes shows up here even if nobody thought to
write a dedicated auth test for that specific new view.
"""

import pytest
from rest_framework.test import APIClient

PROTECTED_GET_ENDPOINTS = [
    "/api/v1/me/",
    "/api/v1/tasks/",
    "/api/v1/submissions/",
    "/api/v1/wallet/",
    "/api/v1/wallet/transactions/",
    "/api/v1/referrals/",
    "/api/v1/referrals/summary/",
    "/api/v1/withdrawals/",
    "/api/v1/notifications/",
    "/api/v1/notifications/preferences/",
]

PROTECTED_ADMIN_GET_ENDPOINTS = [
    "/api/v1/admin/dashboard/",
    "/api/v1/admin/users/",
    "/api/v1/admin/tasks/",
    "/api/v1/admin/submissions/",
    "/api/v1/admin/wallet/transactions/",
    "/api/v1/admin/withdrawals/",
    "/api/v1/admin/referrals/",
    "/api/v1/admin/fraud/events/",
    "/api/v1/admin/audit-logs/",
    "/api/v1/admin/settings/",
]

PUBLIC_ENDPOINTS = [
    "/health/",
]


@pytest.mark.django_db
@pytest.mark.parametrize("path", PROTECTED_GET_ENDPOINTS)
def test_user_endpoint_rejects_unauthenticated_request(path):
    response = APIClient().get(path)
    assert response.status_code == 401, f"{path} should require authentication"


@pytest.mark.django_db
@pytest.mark.parametrize("path", PROTECTED_ADMIN_GET_ENDPOINTS)
def test_admin_endpoint_rejects_unauthenticated_request(path):
    response = APIClient().get(path)
    assert response.status_code == 401, f"{path} should require authentication"


@pytest.mark.django_db
@pytest.mark.parametrize("path", PROTECTED_ADMIN_GET_ENDPOINTS)
def test_admin_endpoint_rejects_authenticated_non_admin(path):
    from apps.core.testing import auth_client, make_active_user

    client = auth_client(APIClient(), make_active_user())
    response = client.get(path)
    assert response.status_code == 403, f"{path} should reject a non-admin user"


@pytest.mark.django_db
@pytest.mark.parametrize("path", PUBLIC_ENDPOINTS)
def test_public_endpoint_does_not_require_authentication(path):
    # The health endpoint checks Redis; mock it so this test checks public
    # access rather than depending on a locally running Redis service.
    with patch("apps.core.views._check_redis", return_value=True):
        response = APIClient().get(path)
    assert response.status_code == 200, f"{path} should not require authentication"
