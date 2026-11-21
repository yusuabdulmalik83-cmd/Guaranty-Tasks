import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole


@pytest.mark.django_db
def test_me_exposes_admin_role_for_regular_user():
    user = make_active_user()
    response = auth_client(APIClient(), user).get("/api/v1/me/")
    assert response.status_code == 200
    assert response.data["admin_role"] is None


@pytest.mark.django_db
def test_me_exposes_admin_role_for_an_admin():
    admin = make_admin_user(role=AdminRole.MODERATOR)
    response = auth_client(APIClient(), admin).get("/api/v1/me/")
    assert response.status_code == 200
    assert response.data["admin_role"] == AdminRole.MODERATOR


@pytest.mark.django_db
def test_me_endpoint_does_not_support_writes():
    """/me/ is a RetrieveAPIView — there is no code path for a client to
    set their own admin_role (or anything else) through this endpoint.
    """
    user = make_active_user()
    client = auth_client(APIClient(), user)
    response = client.patch("/api/v1/me/", {"admin_role": "SUPER_ADMIN"}, format="json")
    assert response.status_code == 405
