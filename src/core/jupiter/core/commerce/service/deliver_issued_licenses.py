"""Email the licenses issued for a self-hosted subscription that haven't been sent."""

import logging

from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.commerce.service.send_license_email import SendLicenseEmailService
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.issued_license.license_file import LicenseFile
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine

LOGGER = logging.getLogger(__name__)


class DeliverIssuedLicensesService:
    """Send a self-hosted buyer the license they were issued, once.

    A self-hosted license is only issued by reconciliation: nobody installs it, so
    the buyer has to be handed the file. It is emailed when it is issued, and at
    every renewal, since each paid period has a file of its own. Hosted licenses
    are installed, and are left alone here.

    What was emailed is noted on the issued license, so that an email that failed
    is tried again the next time the subscription is reconciled (by the next
    webhook, or the hourly sync) instead of being forgotten. Of several that are
    waiting (the service was down over two renewals) only the latest is sent, as
    it is the one that counts, and they are all marked. Sending is at least once:
    two reconciliations at the same moment can both send.
    """

    def __init__(
        self,
        domain_storage_engine: DomainStorageEngine,
        email_sender: EmailSender,
        stripe_client: StripeClient,
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._email_sender = email_sender
        self._stripe_client = stripe_client

    async def do_it(self, ctx: DomainContext, subscription: Subscription) -> int:
        """Email what is waiting for the subscription, and say how many were sent."""
        if subscription.channel != LicenseChannel.SELF_HOSTED:
            return 0

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await uow.get_for(Customer).load_by_id(
                subscription.customer_ref_id
            )
            issued_licenses = await uow.get(
                IssuedLicenseRepository
            ).find_all_for_subscription(subscription.ref_id)
        waiting = [
            issued_license
            for issued_license in issued_licenses
            if not issued_license.is_revoked and issued_license.last_emailed_at is None
        ]
        if len(waiting) == 0:
            return 0
        if customer.email is None:
            LOGGER.warning(
                "Customer %s has no email address: the license can't be sent",
                customer.stripe_customer_id,
            )
            return 0

        latest = max(waiting, key=lambda issued_license: issued_license.ends_at)
        # The call goes outside any transaction, so that none is held while the
        # email service answers. If it fails, nothing is marked.
        await SendLicenseEmailService(
            self._email_sender, self._stripe_client.portal_login_url
        ).do_it(
            customer.email,
            LicenseFile.from_issued_license(latest, subscription.licensee_name),
        )
        await self._mark_emailed(ctx, waiting)
        LOGGER.info(
            "Emailed license %s of subscription %s",
            latest.jti,
            subscription.stripe_subscription_id,
        )
        return 1

    async def _mark_emailed(
        self, ctx: DomainContext, issued_licenses: list[IssuedLicense]
    ) -> None:
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            for issued_license in issued_licenses:
                await uow.get_for(IssuedLicense).save(issued_license.mark_emailed(ctx))
