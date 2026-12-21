"""
Fixtures for mailbox manager tests
"""

import re

import pytest
import responses
from rest_framework import status

from mailbox_manager import factories


## DIMAIL RESPONSES
@pytest.fixture(name="dimail_token_ok")
def fixture_dimail_token_ok():
    """Mock dimail response when /token/ endpoit is given valid credentials."""
    responses.get(
        re.compile(r".*/token/"),
        json={"access_token": "token", "token_type": "bearer"},
        status=status.HTTP_200_OK,
        content_type="application/json",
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


# DIMAIL FIXTURES
# Fixtures communicating directly with the embarked
def wait_server_up(dimail_client):
    count = 0
    while True:
        with dimail_client.use_identity("admin"):
            try:
                _ = dimail_client.get_version()
                # print("UP: Le serveur est enfin en vie")
                return
            except (httpx.ConnectError, httpx.ReadError, httpx.RemoteProtocolError):
                # print("UP: Le serveur est encore mort")
                time.sleep(.1)
                count += 1
                if count > 50:
                    raise Exception("Waited server 5 seconds, was not enough, stop waiting")
            except Exception:
                raise

def wait_server_down(dimail_client):
    count = 0
    while True:
        with dimail_client.use_identity("admin"):
            try:
                _ = dimail_client.get_version()
                # print("DOWN: Le serveur est encore en vie")
            except Exception:
                # J'ai enfin un échec
                # print("DOWN: Le serveur est enfin mort")
                return
            if count > 50:
                raise Exception("Le serveur n'est toujours pas mort 5 secondes après.")
            count += 1
            time.sleep(.1)

@pytest.fixture(scope="function")
def client():
    dimail_client = dimail.Client(
        url="http://localhost:8022"
    )
    dimail_client.add_identity(login="admin", password="vroom-password")
    wait_server_up(dimail_client)

    yield dimail_client

    dimail_client.add_identity(login="admin", password="vroom-password")
    with dimail_client.use_identity("admin"):
        dimail_client.internal_shutdown()
    wait_server_down(dimail_client)

@pytest.fixture(scope="function")
def admin(client):
    res = {
        "login": "admin",
        "password": "vroom-password",
    }
    client.add_identity(**res)
    with client.use_identity(res["login"]):
        user = client.post_user(dimail.raw.models.CreateUser(
            name = res["login"],
            password = res["password"],
            is_admin = True,
            perms = [],
        ))
        assert client.last_response.status_code == 201
        assert isinstance(user, dimail.raw.models.User)
    
    yield res

    # No need to delete the user, the client will be shutdown

@pytest.fixture(scope="function")
def toto(client, admin):
    res = {
        "login": "toto",
        "password": "plop",
    }
    with client.use_identity(admin["login"]):
        user = client.post_user(dimail.raw.models.CreateUser(
            name = res["login"],
            password = res["password"],
            is_admin = False,
            perms = [],
        ))
        assert client.last_response.status_code == 201
        assert isinstance(user, dimail.raw.models.User)
    client.add_identity(**res)
    
    yield res

    # No need to delete the user, the client will be shutdown


@pytest.fixture(scope="function")
def domain(client, admin):
    with client.use_identity(admin["login"]):
        domain = client.post_domain(
            domain = dimail.raw.models.CreateDomain(
                name = "example.com",
                features = [
                    dimail.raw.models.DomainFeature.MAILBOX,
                    dimail.raw.models.DomainFeature.WEBMAIL
                ],
                delivery = dimail.raw.models.Delivery.VIRTUAL,
                context_name = "coincoin",
            )
        )
        assert client.last_response.status_code == 201
        assert isinstance(domain, dimail.raw.models.Domain)

    yield domain
    # No need to delete the domain, the client will be shutdown


@pytest.fixture(scope="function")
def mailbox(client, admin, domain):

    with client.use_identity(admin["login"]):
        mailbox = client.post_mailbox_v2(
            domain_name = domain.name,
            user_name = "bob.ross",
            mailbox = dimail.raw.models.CreateMailbox2.from_dict(
                {
                    "features": ["ox"],
                    "extras": {
                        "ox": {
                            "given_name": "Bob",
                            "sur_name": "Ross",
                            "display_name": "Bob Ross",
                        }
                    }
                }
            )
        )
        assert client.last_response.status_code == 201
        assert isinstance(mailbox, dimail.raw.models.NewMailbox)
    
    yield mailbox
    # No need to delete the mailbox, the client will be shutdown
