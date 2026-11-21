from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _no_real_email_delivery():
    with patch("apps.accounts.services.send_otp_email") as otp_task, patch(
        "apps.accounts.services.send_password_reset_email"
    ) as reset_task:
        yield {"otp": otp_task, "reset": reset_task}
