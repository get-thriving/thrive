"""Make the licenses issued for a subscription match what it has been paid."""

import logging

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.service.install_license import InstallLicenseService
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import (
    DomainStorageEngine,
    DomainUnitOfWork,
    EntityNotFoundError,
)

LOGGER = logging.getLogger(__name__)


class ReconcileSubscriptionService:
    """Issue a license for each paid period of a subscription that has none.

    This is the only code that issues licenses (ADR 0024). It looks at what
    Stripe says was paid, and not at the status of the subscription: a
    `past_due` subscription simply has no new paid invoice, so its license runs
    into its grace, and a canceled one has nothing new, so its last license runs
    out. A plan change shows as a paid invoice for the new price, whose license
    supersedes the current one when it is installed.

    It is idempotent: there is at most one issued license for a subscription and
    an invoice, so running it again, from a webhook or from the hourly cron,
    issues nothing twice. One that was revoked stays so, and is not issued again.

    For a hosted subscription it also installs each new license for the user
    the customer is, through the same service an upload uses. A self-hosted one
    is only issued, for someone to hand over.
    """

    def __init__(
        self,
        domain_storage_engine: DomainStorageEngine,
        stripe_client: StripeClient,
        signing_key: LicenseSigningKey | None,
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._stripe_client = stripe_client
        self._signing_key = signing_key

    async def do_it(
        self, ctx: DomainContext, subscription: Subscription
    ) -> list[IssuedLicense]:
        """Issue what is due for the subscription, and say what was issued."""
        if self._signing_key is None:
            raise RuntimeError(
                "Licenses can't be issued without LICENSE_SIGNING_KID and "
                "LICENSE_SIGNING_PRIVATE_KEY"
            )
        # The call to Stripe goes before the transaction opens, so that it isn't
        # held while we wait.
        invoices = await self._stripe_client.list_paid_invoices(
            subscription.stripe_subscription_id
        )
        # Oldest first, so that a later one finds the earlier ones in place.
        invoices.sort(key=lambda invoice: invoice.period_end)
        await self._stamp_what_is_ours(invoices)

        issued: list[IssuedLicense] = []
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await uow.get_for(Customer).load_by_id(
                subscription.customer_ref_id
            )
            license_domain: LicenseDomain | None = None
            if subscription.channel == LicenseChannel.HOSTED:
                license_domain = await self._license_domain_of(uow, customer)
                if license_domain is None:
                    return []

            for invoice in invoices:
                if await self._is_due(ctx, uow, subscription, invoice) is False:
                    continue
                claims = self._claims_for(subscription, customer, invoice)
                token = LicenseTokenText.from_claims(claims, self._signing_key)
                issued_license = await uow.get_for(IssuedLicense).create(
                    IssuedLicense.new_issued_license(
                        ctx,
                        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                        subscription_ref_id=subscription.ref_id,
                        stripe_invoice_id=invoice.invoice_id,
                        channel=claims.channel,
                        seats=claims.seats,
                        starts_at=claims.starts_at,
                        ends_at=claims.ends_at,
                        token=token,
                        jti=claims.jti,
                    )
                )
                issued.append(issued_license)
                if license_domain is not None:
                    await InstallLicenseService().do_it(
                        ctx,
                        uow,
                        license_domain.ref_id,
                        VerifiedLicense(
                            token=token, kid=self._signing_key.kid, claims=claims
                        ),
                        LicenseSource.STRIPE,
                    )
                LOGGER.info(
                    "Issued license %s for invoice %s of subscription %s",
                    claims.jti,
                    invoice.invoice_id,
                    subscription.stripe_subscription_id,
                )
        return issued

    async def _stamp_what_is_ours(self, invoices: list[StripeInvoiceSnapshot]) -> None:
        """Say in Stripe where the invoices of the subscription are from.

        Stripe makes them, and doesn't copy the subscription's stamp. It is a
        note for people, so a failure is logged, and the next run tries again.
        """
        for invoice in invoices:
            if invoice.origin is not None:
                continue
            try:
                await self._stripe_client.stamp_invoice(invoice.invoice_id)
            except Exception:
                LOGGER.exception(
                    "Could not stamp invoice %s: the next sync tries again",
                    invoice.invoice_id,
                )

    @staticmethod
    async def _license_domain_of(
        uow: DomainUnitOfWork, customer: Customer
    ) -> LicenseDomain | None:
        """Where a hosted license goes, or None if there is nobody to give it to."""
        if customer.user_ref_id is None:
            LOGGER.warning(
                "Customer %s of a hosted subscription is not a user: no license issued",
                customer.stripe_customer_id,
            )
            return None
        try:
            return await uow.get_for(LicenseDomain).load_by_parent(customer.user_ref_id)
        except EntityNotFoundError:
            LOGGER.warning(
                "User %s of customer %s is gone: no license issued",
                customer.user_ref_id,
                customer.stripe_customer_id,
            )
            return None

    @staticmethod
    async def _is_due(
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        subscription: Subscription,
        invoice: StripeInvoiceSnapshot,
    ) -> bool:
        """Whether a paid invoice still needs its license."""
        if (
            await uow.get(IssuedLicenseRepository).find_by_subscription_and_invoice(
                subscription.ref_id, invoice.invoice_id
            )
            is not None
        ):
            return False
        grace_ends_at = invoice.period_end.add_minutes(
            subscription.price_lookup_key.grace_days.the_days * 24 * 60
        )
        # A period that is over, grace included, has nothing left to license.
        return ctx.action_timestamp < grace_ends_at

    @staticmethod
    def _claims_for(
        subscription: Subscription,
        customer: Customer,
        invoice: StripeInvoiceSnapshot,
    ) -> LicenseClaims:
        """What the license for a paid period says."""
        key = subscription.price_lookup_key
        hosted = subscription.channel == LicenseChannel.HOSTED
        return LicenseClaims(
            jti=LicenseJti.new_jti(),
            channel=subscription.channel,
            holder_kind=(
                LicenseHolderKind.USER if hosted else LicenseHolderKind.INSTANCE
            ),
            holder_user_ref_id=customer.user_ref_id if hosted else None,
            seats=key.seats,
            starts_at=invoice.period_start,
            ends_at=invoice.period_end,
            grace_days=key.grace_days,
            licensee_name=subscription.licensee_name,
            licensee_email=customer.email,
        )
