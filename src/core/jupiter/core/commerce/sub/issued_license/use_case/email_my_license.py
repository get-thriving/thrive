"""Email a self-hosted buyer their current license again."""

import logging
from typing import Final, cast

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.send_license_email import SendLicenseEmailService
from jupiter.core.commerce.sub.customer.root import CustomerRepository
from jupiter.core.commerce.sub.issued_license.license_file import LicenseFile
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.subscription.root import SubscriptionRepository
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

LOGGER = logging.getLogger(__name__)

# How long a license waits after it was emailed before it will be emailed again
# because someone asked. It is what stops the page from being used to flood a
# customer's inbox.
COOLDOWN_MINUTES: Final[int] = 10


@use_case_args
class EmailMyLicenseArgs(UseCaseArgsBase):
    """Email my license args."""

    email_address: EmailAddress


@use_case_result
class EmailMyLicenseResult(UseCaseResultBase):
    """Email my license result: it says nothing, whoever asked."""


@secure_class
@guest_mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class EmailMyLicenseUseCase(
    JupiterGuestMutationUseCase[EmailMyLicenseArgs, EmailMyLicenseResult]
):
    """Email the current license to an address that has a self-hosted subscription.

    For a buyer who lost the email, and who has no account to sign in to. It is
    open to anyone, so it must not tell anyone anything: it answers the same
    whether or not the address is a customer's, and a failure to send is logged,
    not shown. The file only ever goes to the address it is asked for, which is
    the one on record, and only for a subscription that is not over. A license
    that was emailed in the last few minutes is not sent again, which keeps the
    page from being used to flood someone's inbox.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: EmailMyLicenseArgs,
    ) -> EmailMyLicenseResult:
        """Execute the command's action."""
        ctx = context.domain_context
        send = SendLicenseEmailService(
            self._ports.email_sender, self._ports.stripe_client.portal_login_url
        )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            customers = await uow.get(CustomerRepository).find_all_by_email(
                args.email_address
            )
            due: list[tuple[EmailAddress, LicenseFile, IssuedLicense]] = []
            for customer in customers:
                # Found by its email address, so it has one.
                email = cast(EmailAddress, customer.email)
                subscriptions = await uow.get(
                    SubscriptionRepository
                ).find_all_for_customer(customer.ref_id)
                for subscription in subscriptions:
                    if (
                        subscription.channel != LicenseChannel.SELF_HOSTED
                        or subscription.status.is_over
                    ):
                        continue
                    issued_licenses = [
                        issued_license
                        for issued_license in await uow.get(
                            IssuedLicenseRepository
                        ).find_all_for_subscription(subscription.ref_id)
                        if not issued_license.is_revoked
                    ]
                    if len(issued_licenses) == 0:
                        continue
                    latest = max(
                        issued_licenses,
                        key=lambda issued_license: issued_license.ends_at,
                    )
                    if (
                        latest.last_emailed_at is not None
                        and ctx.action_timestamp.mins_since(latest.last_emailed_at)
                        < COOLDOWN_MINUTES
                    ):
                        continue
                    due.append(
                        (
                            email,
                            LicenseFile.from_issued_license(
                                latest, subscription.licensee_name
                            ),
                            latest,
                        )
                    )

        for email, license_file, issued_license in due:
            try:
                await send.do_it(email, license_file)
                async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                    await uow.get_for(IssuedLicense).save(
                        issued_license.mark_emailed(ctx)
                    )
            except Exception:
                # Not shown: that something was sent is what a stranger must not
                # be able to tell.
                LOGGER.exception("Could not email license %s", issued_license.jti)
        return EmailMyLicenseResult()
