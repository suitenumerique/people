"""Test the `setup_dimail_db` management command"""

import json

from django.contrib.auth import get_user_model
from django.core.management import call_command

import httpx2
import pytest
import responses

from mailbox_manager import factories as mailbox_factories
from mailbox_manager.management.commands.setup_dimail_db import DIMAIL_URL, admin

pytestmark = pytest.mark.django_db

admin_auth = (admin["username"], admin["password"])
User = get_user_model()


@pytest.mark.httpx2_mock(can_send_already_matched_responses=True)
def test_commands_setup_dimail_db(settings, httpx2_mock):
    """The create_demo management command should create objects as expected."""
    settings.DEBUG = True  # required to run the command

    # mock dimail API
    httpx2_mock.add_response(method="POST", url=f"{DIMAIL_URL}/users/", status_code=201)
    httpx2_mock.add_response(
        method="POST", url=f"{DIMAIL_URL}/domains/", status_code=201
    )

    call_command("setup_dimail_db")

    # check dimail API received the expected requests
    requests = httpx2_mock.get_requests()

    assert len(requests) == 2
    assert requests[0].url == f"{DIMAIL_URL}/users/"
    assert (
        requests[0].content
        == b'{"name":"admin","password":"admin","is_admin":true,"perms":[]}'
    )

    assert requests[1].url == f"{DIMAIL_URL}/users/"
    assert requests[1].content == (
        b'{"name":"la_regie","password":"password","is_admin":false,'
        b'"perms":["new_domain","create_users","manage_users"]}'
    )

    # check the command with "populate-from-people" option
    mailbox_factories.MailDomainFactory(name="some.domain.com")

    call_command("setup_dimail_db", "--populate-from-people")

    requests = httpx2_mock.get_requests()
    # check dimail API received the expected requests
    assert len(requests) == 5  # 2 previous + 3 new
    dimail_calls = [
        (str(request.url), json.loads(request.content)["name"]) for request in requests
    ]
    assert dimail_calls[2] == (f"{DIMAIL_URL}/users/", "admin")
    assert dimail_calls[3] == (f"{DIMAIL_URL}/users/", "la_regie")
    assert dimail_calls[4] == (f"{DIMAIL_URL}/domains/", "some.domain.com")
