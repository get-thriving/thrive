"""Load one subscription of the user, and what it paid for."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.load_own_subscription import (
    LoadOwnSubscriptionService,
)
from jupiter.core.commerce.sub.issued_license.invoice_summary import InvoiceSummary
from jupiter.core.commerce.sub.issued_license.root import IssuedLicenseRepository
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
class SubscriptionLoadArgs(UseCaseArgsBase):
    """Subscription load args."""

    ref_id: EntityId


@use_case_result
class SubscriptionLoadResult(UseCaseResultBase):
    """Subscription load result."""

    subscription: SubscriptionSummary
    # What it paid for, newest first.
    invoices: list[InvoiceSummary]


@readonly_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class SubscriptionLoadUseCase(
    JupiterTransactionalLoggedInReadOnlyUseCase[
        SubscriptionLoadArgs, SubscriptionLoadResult
    ]
):
    """Load one subscription of the user, and what it paid for."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: SubscriptionLoadArgs,
    ) -> SubscriptionLoadResult:
        """Execute the command's action."""
        subscription = await LoadOwnSubscriptionService().do_it(
            uow, context.user, args.ref_id
        )
        issued_licenses = await uow.get(
            IssuedLicenseRepository
        ).find_all_for_subscription(subscription.ref_id)
        return SubscriptionLoadResult(
            subscription=SubscriptionSummary.from_subscription(subscription),
            invoices=[
                InvoiceSummary.from_issued_license(issued_license)
                for issued_license in issued_licenses
            ],
        )
