from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.core.testing import auth_client, make_active_user, make_admin_user
from apps.users.models import AdminRole
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService


@pytest.mark.django_db
@pytest.mark.parametrize(
    "role", [AdminRole.ADMIN, AdminRole.MODERATOR, AdminRole.FINANCE, AdminRole.SUPPORT, AdminRole.SUPER_ADMIN]
)
def test_every_admin_role_can_view_the_dashboard(role):
    admin = make_admin_user(f"{role.lower()}@example.com", role=role)
    response = auth_client(APIClient(), admin).get("/api/v1/admin/dashboard/")
    assert response.status_code == 200
    assert "users" in response.data and "wallet" in response.data


@pytest.mark.django_db
def test_regular_user_cannot_view_the_dashboard():
    user = make_active_user()
    response = auth_client(APIClient(), user).get("/api/v1/admin/dashboard/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_dashboard_reflects_real_counts():
    make_active_user("a@example.com")
    make_active_user("b@example.com")
    WalletService.record_transaction(
        user=make_active_user("c@example.com"), transaction_type=TransactionType.BONUS, amount=Decimal("10.00")
    )
    admin = make_admin_user()

    response = auth_client(APIClient(), admin).get("/api/v1/admin/dashboard/")
    assert response.status_code == 200
    assert response.data["users"]["total"] >= 4  # a, b, c, admin
    assert Decimal(response.data["wallet"]["total_balance_held"]) == Decimal("10.00")
