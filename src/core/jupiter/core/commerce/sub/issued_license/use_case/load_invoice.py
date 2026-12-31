"""Load one invoice of the user."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.load_own_subscription import (
    LoadOwnSubscriptionService,
)
from jupiter.core.commerce.sub.issued_license.invoice_summary import InvoiceSummary
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseNotFoundError,
)
from jupiter.core.commerce.sub.subscription.root import SubscriptionNotFoundError
from jupiter.core.commerce.sub.subscription.subscription_summary import (
    SubscriptionSummary,
)
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterTransactionalLoggedInReadOnlyUseCase,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InvoiceLoadArgs(UseCaseArgsBase):
    """Invoice load args."""

    ref_id: EntityId


@use_case_result
class InvoiceLoadResult(UseCaseResultBase):
    """Invoice load result."""

    invoice: InvoiceSummary
    # The subscription the invoice is of.
    subscription: SubscriptionSummary


@readonly_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class InvoiceLoadUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[InvoiceLoadArgs, InvoiceLoadResult]
):
    """Load one invoice of the user: the period it paid for, and its subscription."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: InvoiceLoadArgs,
    ) -> InvoiceLoadResult:
        """Execute the command's action."""
        try:
            issued_license = await uow.get_for(IssuedLicense).load_by_id(args.ref_id)
            subscription = await LoadOwnSubscriptionService().do_it(
                uow, context.user, issued_license.subscription_ref_id
            )
        except (IssuedLicenseNotFoundError, SubscriptionNotFoundError):
            # Whose it is, or whether it exists, is not for anyone else to tell.
            raise IssuedLicenseNotFoundError(
                f"Invoice with id {args.ref_id} not found"
            ) from None
        return InvoiceLoadResult(
            invoice=InvoiceSummary.from_issued_license(issued_license),
            subscription=SubscriptionSummary.from_subscription(subscription),
        )
