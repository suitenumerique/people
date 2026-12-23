"""
Fixtures for mailbox manager tests
"""

from django.conf import settings

import pytest
from rest_framework import status

from mailbox_manager import factories

DIMAIL_API = settings.MAIL_PROVISIONING_API_URL


## DIMAIL RESPONSES
@pytest.fixture(name="dimail_token_ok")
def fixture_dimail_token_ok(httpx2_mock):
    """Mock dimail response when /token/ endpoit is given valid credentials."""
    httpx2_mock.add_response(
        method="GET",
        url=f"{DIMAIL_API}/token/",
        json={"access_token": "token", "token_type": "bearer"},
        status_code=status.HTTP_200_OK,
    )


@pytest.fixture(name="mailbox_data")
def fixture_mailbox_data():
    """Provides valid mailbox data for tests."""
    example = factories.MailboxFactory.build()
    return {
        "first_name": example.first_name,
        "last_name": example.last_name,
        "local_part": example.local_part,
        "secondary_email": example.secondary_email,
    }
