"""
Tests for MailDomains API endpoint in People's app mailbox_manager. Focus on "create" action.
"""

import json
import logging
import re

import httpx2
import pytest
import responses
from rest_framework import status
from rest_framework.test import APIClient

from core import factories as core_factories

from mailbox_manager import enums, factories, models
from mailbox_manager.tests.fixtures.dimail import (
    CHECK_DOMAIN_BROKEN,
    CHECK_DOMAIN_OK,
    DOMAIN_SPEC,
)

pytestmark = pytest.mark.django_db


def test_api_mail_domains__create_anonymous():
    """Anonymous users should not be allowed to create mail domains."""

    response = APIClient().post(
        "/api/v1.0/mail-domains/",
        {
            "name": "mydomain.com",
        },
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert not models.MailDomain.objects.exists()


def test_api_mail_domains__create_name_unique():
    """
    Creating domain should raise an error if already existing name.
    """
    existing_domain = factories.MailDomainFactory()

    client = APIClient()
    client.force_login(core_factories.UserFactory(can_register_domains=True))

    response = client.post(
        "/api/v1.0/mail-domains/",
        {"name": existing_domain.name},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["name"] == ["Mail domain with this name already exists."]


def test_api_mail_domains__create_authenticated(httpx2_mock):
    """
    Authenticated users should be able to create mail domains
    and should automatically be added as owner of the newly created domain.
    """
    user = core_factories.UserFactory(can_register_domains=True)

    client = APIClient()
    client.force_login(user)

    domain_name = "test.domain.fr"

    httpx2_mock.add_response(
        method="POST",
        url=re.compile(r".*/domains/"),
        json={
            "name": domain_name,
        },
        status_code=status.HTTP_201_CREATED,
    )
    body_content_domain1 = CHECK_DOMAIN_BROKEN.copy()
    body_content_domain1["name"] = domain_name
    httpx2_mock.add_response(
        method="GET",
        url=re.compile(rf".*/domains/{domain_name}/check"),
        json=body_content_domain1,
        status_code=status.HTTP_200_OK,
    )
    httpx2_mock.add_response(
        method="GET",
        url=re.compile(rf".*/domains/{domain_name}/spec/"),
        json=DOMAIN_SPEC,
        status_code=status.HTTP_200_OK,
    )
    response = client.post(
        "/api/v1.0/mail-domains/",
        {
            "name": domain_name,
            "context": "null",
            "features": ["webmail"],
            "support_email": f"support@{domain_name}",
        },
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED
    domain = models.MailDomain.objects.get()

    # response is as expected
    assert response.json() == {
        "id": str(domain.id),
        "name": domain.name,
        "slug": domain.slug,
        "status": enums.MailDomainStatusChoices.ACTION_REQUIRED,
        "created_at": domain.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": domain.updated_at.isoformat().replace("+00:00", "Z"),
        "abilities": domain.get_abilities(user),
        "count_mailboxes": 0,
        "support_email": domain.support_email,
        "last_check_details": body_content_domain1,
        "action_required_details": {
            "cname_imap": "Il faut un CNAME 'imap.example.fr' qui renvoie vers "
            "'imap.ox.numerique.gouv.fr.'",
            "cname_smtp": "Le CNAME pour 'smtp.example.fr' n'est pas bon, "
            "il renvoie vers 'ns0.ovh.net.' et je veux 'smtp.ox.numerique.gouv.fr.'",
            "cname_webmail": "Il faut un CNAME 'webmail.example.fr' qui "
            "renvoie vers 'webmail.ox.numerique.gouv.fr.'",
            "dkim": "Il faut un DKIM record, avec la bonne clef",
            "mx": "Je veux que le MX du domaine soit mx.ox.numerique.gouv.fr., "
            "or je trouve example-fr.mail.protection.outlook.com.",
            "spf": "Le SPF record ne contient pas include:_spf.ox.numerique.gouv.fr",
        },
        "expected_config": DOMAIN_SPEC,
    }

    # a new domain with status "action required" is created and authenticated user is the owner
    assert domain.status == enums.MailDomainStatusChoices.ACTION_REQUIRED
    assert domain.last_check_details == body_content_domain1
    assert domain.name == domain_name
    assert domain.accesses.filter(role="owner", user=user).exists()


## SYNC TO DIMAIL
def test_api_mail_domains__create_dimail_domain(caplog, httpx2_mock):
    """
    Creating a domain should trigger a call to create a domain on dimail too.
    """
    caplog.set_level(logging.INFO)

    user = core_factories.UserFactory(can_register_domains=True)
    client = APIClient()
    client.force_login(user)
    domain_name = "test.fr"

    httpx2_mock.add_response(
        method="POST",
        url=re.compile(r".*/domains/"),
        json={
            "name": domain_name,
        },
        status_code=status.HTTP_201_CREATED,
    )
    body_content_domain1 = CHECK_DOMAIN_OK.copy()
    body_content_domain1["name"] = domain_name
    httpx2_mock.add_response(
        method="GET",
        url=re.compile(rf".*/domains/{domain_name}/check"),
        json=body_content_domain1,
        status_code=status.HTTP_200_OK,
    )
    httpx2_mock.add_response(
        method="GET",
        url=re.compile(rf".*/domains/{domain_name}/spec/"),
        json=DOMAIN_SPEC,
        status_code=status.HTTP_200_OK,
    )
    response = client.post(
        "/api/v1.0/mail-domains/",
        {
            "name": domain_name,
            "support_email": f"support@{domain_name}",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED

    # Logger
    log_messages = [msg.message for msg in caplog.records]
    assert (
        f"Domain {domain_name} successfully created on dimail by user {user.sub}"
        in log_messages
    )


def test_api_mail_domains__no_creation_when_dimail_duplicate(
    client, caplog, httpx2_mock
):
    """No domain should be created when dimail returns a 409 conflict."""
    user = core_factories.UserFactory(can_register_domains=True)

    client.force_login(user)
    domain_name = "test.fr"
    dimail_error = {
        "status_code": status.HTTP_409_CONFLICT,
        "detail": "Domain already exists",
    }
    httpx2_mock.add_response(
        method="POST",
        url=re.compile(r".*/domains/"),
        json={"detail": dimail_error["detail"]},
        status_code=dimail_error["status_code"],
    )

    with pytest.raises(httpx2.HTTPError):
        response = client.post(
            "/api/v1.0/mail-domains/",
            {
                "name": domain_name,
                "support_email": f"support@{domain_name}",
            },
            format=json,
        )

        assert response.status_code == dimail_error["status_code"]
        assert response.json() == dimail_error["detail"]

    # check logs
    assert len(caplog.records) == 3
    record = caplog.records[1]
    assert record.levelname == "ERROR"
    assert (
        record.message
        == "[DIMAIL] unexpected error: 409 {'detail': 'Domain already exists'}"
    )


# TEST CLAIMS
def test_api_mail_domains__create_wrong_claims():
    """User with the wrong OIDC claim cannot create domain."""
    user = core_factories.UserFactory(can_register_domains=False)

    client = APIClient()
    client.force_login(user)

    domain_name = "test.domain.fr"

    response = client.post(
        "/api/v1.0/mail-domains/",
        {
            "name": domain_name,
            "support_email": f"support@{domain_name}",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
