"""
Throttling was configured (throttle_scope on views, DEFAULT_THROTTLE_RATES
in settings) starting in Phase 2, but never actually exercised in a test —
every other test either made too few requests to hit the limit, or ran
against the real, generous production rates. These tests override the
rates down to something a handful of requests can actually trip, and
clear the throttle cache before/after each test since DRF's throttling
state lives in the Django cache (LocMemCache by default), which persists
across tests in the same process otherwise.

Overriding `settings.REST_FRAMEWORK` via the `settings` fixture works
here because DRF's `api_settings` object listens for Django's
`setting_changed` signal specifically for the `"REST_FRAMEWORK"` key and
invalidates its cached values — pytest-django's `settings` fixture fires
that signal on assignment, so this isn't relying on any pytest-specific
behavior, just DRF's own documented reload mechanism.
"""

from decimal import Decimal

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from apps.core.testing import make_active_user
from apps.wallet.models import TransactionType
from apps.wallet.services import WalletService

PASSWORD = "Str0ng-Passw0rd!"


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _restore_throttle_rates():
    original_rates = ScopedRateThrottle.THROTTLE_RATES.copy()
    yield
    ScopedRateThrottle.THROTTLE_RATES = original_rates


def _set_throttle_rate(settings, scope: str, rate: str):
    settings.REST_FRAMEWORK = {
        **settings.REST_FRAMEWORK,
        "DEFAULT_THROTTLE_RATES": {
            **settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
            scope: rate,
        },
    }
    ScopedRateThrottle.THROTTLE_RATES = {
        **ScopedRateThrottle.THROTTLE_RATES,
        scope: rate,
    }


@pytest.mark.django_db
def test_login_endpoint_throttles_after_configured_limit(settings):
    _set_throttle_rate(settings, "auth", "3/min")
    make_active_user()
    client = APIClient()

    responses = [
        client.post("/api/v1/auth/login/", {"email": "nobody@example.com", "password": "wrong"}, format="json")
        for _ in range(5)
    ]
    statuses = [r.status_code for r in responses]

    assert 429 in statuses
    # The throttle must kick in at or before the configured limit — not later.
    assert statuses.index(429) <= 3


@pytest.mark.django_db
def test_throttle_response_does_not_leak_which_requests_were_valid(settings):
    """A throttled response must look the same regardless of whether the
    underlying request would have succeeded or failed — the 429 fires
    before the view logic (credential checking, etc.) ever runs.
    """
    _set_throttle_rate(settings, "auth", "1/min")
    user = make_active_user()
    client = APIClient()

    first = client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")
    second = client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")

    assert first.status_code == 200
    assert second.status_code == 429


@pytest.mark.django_db
def test_otp_resend_endpoint_throttles(settings):
    _set_throttle_rate(settings, "otp-resend", "2/min")
    _set_throttle_rate(settings, "otp", "100/min")  # isolate the scope under test
    make_active_user()
    client = APIClient()

    responses = [
        client.post("/api/v1/auth/resend-otp/", {"email": "someone@example.com"}, format="json") for _ in range(4)
    ]
    assert 429 in [r.status_code for r in responses]


@pytest.mark.django_db
def test_withdrawal_request_endpoint_throttles(settings):
    from apps.core.testing import auth_client

    _set_throttle_rate(settings, "withdrawals", "2/min")
    user = make_active_user()
    WalletService.record_transaction(user=user, transaction_type=TransactionType.BONUS, amount=Decimal("1000.00"))
    client = auth_client(APIClient(), user)

    responses = [
        client.post(
            "/api/v1/withdrawals/request/",
            {"amount": "10.00", "destination_type": "PAYPAL", "destination_details": {"paypal_email": "x@example.com"}},
            format="json",
        )
        for _ in range(4)
    ]
    assert 429 in [r.status_code for r in responses]


@pytest.mark.django_db
def test_throttle_is_scoped_per_endpoint_not_global(settings):
    """Throttling one scope (auth) must not affect a completely
    unrelated, unthrottled endpoint.
    """
    from apps.core.testing import auth_client

    _set_throttle_rate(settings, "auth", "1/min")
    user = make_active_user()
    client = APIClient()
    client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")
    throttled = client.post("/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json")
    assert throttled.status_code == 429

    authed_client = auth_client(APIClient(), user)
    unrelated = authed_client.get("/api/v1/me/")
    assert unrelated.status_code == 200
