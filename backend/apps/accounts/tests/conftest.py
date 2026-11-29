from django.core.cache import cache
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _clear_accounts_test_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _no_real_email_delivery():
    """Tests exercise the OTP/reset flow end-to-end except for the actual
    Celery enqueue, which would otherwise require a running Redis broker.
    The plaintext code passed to these tasks is captured via call_args so
    tests can assert against it without ever touching the database.
    """
    with patch("apps.accounts.services.send_otp_email") as otp_task, patch(
        "apps.accounts.services.send_password_reset_email"
    ) as reset_task:
        yield {"otp": otp_task, "reset": reset_task}
