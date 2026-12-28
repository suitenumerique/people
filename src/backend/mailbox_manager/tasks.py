"""Mailbox manager tasks."""

import time

from django.conf import settings
from django.core.exceptions import ValidationError

import requests
from celery import Celery
from celery.schedules import crontab
from celery.utils.log import get_task_logger

from mailbox_manager import enums
from mailbox_manager.models import MailDomain
from mailbox_manager.utils.dimail import DimailAPIClient
from people.celery_app import app as celery_app

logger = get_task_logger(__name__)


@celery_app.on_after_finalize.connect
def setup_periodic_tasks(sender: Celery, **kwargs):
    """Setup periodic tasks."""
    sender.add_periodic_task(
        crontab(hour="2", minute="00"),
        import_missing_dimail_objects.s(),
        name="import missing mailboxes and aliases from dimail every night",
        serializer="json",
    )


@celery_app.task
def fetch_domains_status_task(status: str):
    """Celery task to call dimail to check and update domains status."""
    client = DimailAPIClient()
    changed_domains = []
    for domain in MailDomain.objects.filter(status=status):
        old_status = domain.status
        # wait 10 seconds between each domain treatment to avoid overloading dimail
        time.sleep(settings.MAIL_CHECK_DOMAIN_INTERVAL)
        try:
            client.fetch_domain_status(domain)
        except requests.exceptions.HTTPError as err:
            logger.exception(
                "Failed to fetch status for domain %s: %s", domain.name, err
            )
        else:
            if old_status != domain.status:
                domain.notify_status_change()
                changed_domains.append(f"{domain.name} ({domain.status})")
    return changed_domains


@celery_app.task
def import_missing_dimail_objects():
    """Celery task to import missing mailboxes from dimail."""
    client = DimailAPIClient()

    for domain in MailDomain.objects.filter(
        status=enums.MailDomainStatusChoices.ENABLED
    ):
        try:
            client.import_mailboxes(domain)
            client.import_aliases(domain)
        except (requests.exceptions.RequestException, ValidationError) as err:
            logger.exception(
                "Failed to import objects for domain %s: %s", domain.name, err
            )
