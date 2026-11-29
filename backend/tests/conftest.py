from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _no_real_email_delivery():
    with patch("apps.accounts.services.send_otp_email") as otp_task, patch(
        "apps.accounts.services.send_password_reset_email"
    ) as reset_task, patch(
        "apps.notifications.services.send_notification_email"
    ) as notification_task:
        yield {
            "otp": otp_task,
            "reset": reset_task,
            "notification": notification_task,
        }


def issued_otp_code(mock_bundle) -> str:
    """Extracts the plaintext OTP from the mocked Celery task's call args
    — the same code the (mocked-away) email would have contained. Mirrors
    the equivalent helper in apps/accounts/tests/test_otp.py.
    """
    return mock_bundle["otp"].delay.call_args[0][1]
