"""Load what the user has bought: their customer, subscriptions and invoices."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.sub.customer.customer_summary import CustomerSummary
from jupiter.core.commerce.sub.customer.root import CustomerRepository
from jupiter.core.commerce.sub.issued_license.invoice_summary import InvoiceSummary
from jupiter.core.commerce.sub.issued_license.root import IssuedLicenseRepository
from jupiter.core.commerce.sub.subscription.root import SubscriptionRepository
from jupiter.core.commerce.sub.subscription.subscription_summary import (
    SubscriptionSummary,
)
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class LoadBillingArgs(UseCaseArgsBase):
    """Load billing args."""


@use_case_result
class LoadBillingResult(UseCaseResultBase):
    """Load billing result."""

    # None for someone who never started a checkout.
    customer: CustomerSummary | None
    # Newest first.
    subscriptions: list[SubscriptionSummary]
    # What the subscriptions paid for, newest first.
    invoices: list[InvoiceSummary]


@readonly_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class LoadBillingUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[LoadBillingArgs, LoadBillingResult]
):
    """Load what the user has bought, from the mirror of Stripe that commerce keeps.

    It never calls Stripe, so it is as fast as any page, and it is open to a user
    whose account is read-only, who is who needs to see why.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: LoadBillingArgs,
    ) -> LoadBillingResult:
        """Execute the command's action."""
        customer = await uow.get(CustomerRepository).find_by_user_ref_id(
            context.user.ref_id
        )
        if customer is None:
            return LoadBillingResult(customer=None, subscriptions=[], invoices=[])

        subscriptions = await uow.get(SubscriptionRepository).find_all_for_customer(
            customer.ref_id
        )
        issued_licenses = [
            issued_license
            for subscription in subscriptions
            for issued_license in await uow.get(
                IssuedLicenseRepository
            ).find_all_for_subscription(subscription.ref_id)
        ]
        issued_licenses.sort(key=lambda found: found.ref_id.as_int(), reverse=True)
        return LoadBillingResult(
            customer=CustomerSummary.from_customer(customer),
            subscriptions=[
                SubscriptionSummary.from_subscription(subscription)
                for subscription in subscriptions
            ],
            invoices=[
                InvoiceSummary.from_issued_license(issued_license)
                for issued_license in issued_licenses
            ],
        )
