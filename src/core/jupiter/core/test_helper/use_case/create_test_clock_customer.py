"""Make the user a customer on a Stripe test clock, for tests of renewals."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.ensure_user_customer import (
    EnsureUserCustomerService,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
from jupiter.core.env import Env
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class CreateTestClockCustomerArgs(UseCaseArgsBase):
    """Create test clock customer args."""

    # The id of a test clock of the Stripe sandbox, which the test made.
    test_clock_id: str


@use_case_result
class CreateTestClockCustomerResult(UseCaseResultBase):
    """Create test clock customer result."""

    stripe_customer_id: StripeCustomerId


@mutation_use_case(
    exclude_globally=[Env.PRODUCTION], only_for_globally=[JupiterCommerceBackend.STRIPE]
)
class CreateTestClockCustomerUseCase(
    JupiterLoggedInMutationUseCase[
        CreateTestClockCustomerArgs, CreateTestClockCustomerResult
    ]
):
    """Make the user a customer whose time is that of a Stripe test clock.

    A test helper: it is not there in production, and it only works against a
    Stripe sandbox, which is where test clocks are. A subscription is a customer's,
    and a customer can only be put on a clock when it is made, so a test that
    wants to see a month go by makes the customer here, before the user buys.
    Checkout then uses it, as it does for any customer the user already is.
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CreateTestClockCustomerArgs,
    ) -> CreateTestClockCustomerResult:
        """Execute the command's action."""
        customer = await EnsureUserCustomerService(
            self._ports.domain_storage_engine, self._ports.stripe_client
        ).do_it(context.domain_context, context.user, args.test_clock_id)
        return CreateTestClockCustomerResult(
            stripe_customer_id=customer.stripe_customer_id
        )
