"""Send a subscriber to the customer portal, to manage their subscription."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.sub.customer.root import CustomerRepository
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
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
class CreatePortalSessionArgs(UseCaseArgsBase):
    """Create portal session args."""

    # Where the portal sends the person back to, built by the web UI.
    return_url: SystemUrl


@use_case_result
class CreatePortalSessionResult(UseCaseResultBase):
    """Create portal session result."""

    # The page to send the person to.
    url: URL


@secure_class
@mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class CreatePortalSessionUseCase(
    JupiterLoggedInMutationUseCase[CreatePortalSessionArgs, CreatePortalSessionResult]
):
    """Open the customer portal for the user who asks.

    There is nothing to manage for someone who never bought anything, so it
    refuses them. It is open to a user whose account is read-only, since the
    portal is where they fix a payment that failed.
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CreatePortalSessionArgs,
    ) -> CreatePortalSessionResult:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            customer = await uow.get(CustomerRepository).find_by_user_ref_id(
                context.user.ref_id
            )
        if customer is None:
            raise InputValidationError("There is no subscription to manage yet.")
        return CreatePortalSessionResult(
            url=await self._ports.stripe_client.create_portal_session(
                customer.stripe_customer_id, args.return_url
            )
        )
