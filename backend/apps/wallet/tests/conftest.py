from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _no_notification_email_delivery():
    with patch("apps.notifications.services.send_notification_email"):
        yield
