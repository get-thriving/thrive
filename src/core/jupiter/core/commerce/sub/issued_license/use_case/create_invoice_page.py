"""Send a customer to Stripe's page for one of their invoices."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.load_own_subscription import (
    LoadOwnSubscriptionService,
)
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseNotFoundError,
)
from jupiter.core.commerce.sub.subscription.root import SubscriptionNotFoundError
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class CreateInvoicePageArgs(UseCaseArgsBase):
    """Create invoice page args."""

    ref_id: EntityId


@use_case_result
class CreateInvoicePageResult(UseCaseResultBase):
    """Create invoice page result."""

    # The page to send the person to.
    url: URL


@secure_class
@mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class CreateInvoicePageUseCase(
    JupiterLoggedInMutationUseCase[CreateInvoicePageArgs, CreateInvoicePageResult]
):
    """Get the address of Stripe's page for an invoice of the user who asks.

    The page shows the invoice, with its receipt and PDF, to whoever has the
    address, without signing in. Stripe lets the address expire, so it is asked
    for each time and never kept. It is open to a user whose account is
    read-only, as the rest of billing is.
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CreateInvoicePageArgs,
    ) -> CreateInvoicePageResult:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            try:
                issued_license = await uow.get_for(IssuedLicense).load_by_id(
                    args.ref_id
                )
                await LoadOwnSubscriptionService().do_it(
                    uow, context.user, issued_license.subscription_ref_id
                )
            except (IssuedLicenseNotFoundError, SubscriptionNotFoundError):
                # Whose it is, or whether it exists, is not for anyone else to tell.
                raise IssuedLicenseNotFoundError(
                    f"Invoice with id {args.ref_id} not found"
                ) from None
        url = await self._ports.stripe_client.retrieve_invoice_page_url(
            issued_license.stripe_invoice_id
        )
        if url is None:
            raise InputValidationError("Stripe has no page for this invoice.")
        return CreateInvoicePageResult(url=url)
