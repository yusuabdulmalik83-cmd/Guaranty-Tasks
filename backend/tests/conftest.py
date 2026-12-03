from unittest.mock import patch
import pytest


@pytest.fixture(autouse=True)
def _no_real_notification_email():
    with patch("apps.notifications.services.send_notification_email"):
        yield
