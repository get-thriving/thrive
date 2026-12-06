"""Start buying a license for a self-hosted instance, with no account."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class StartSelfHostedCheckoutArgs(UseCaseArgsBase):
    """Start self-hosted checkout args."""

    # Who the license is for, shown on the instance that takes it up.
    licensee_name: LicenseeName
    # Where Stripe sends the buyer once they paid, or changed their mind. The web
    # UI builds them from its own address, since the WebAPI doesn't know it.
    success_url: SystemUrl
    cancel_url: SystemUrl


@use_case_result
class StartSelfHostedCheckoutResult(UseCaseResultBase):
    """Start self-hosted checkout result."""

    # The Checkout page to send the buyer to.
    url: URL


@secure_class
@guest_mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class StartSelfHostedCheckoutUseCase(
    JupiterGuestMutationUseCase[
        StartSelfHostedCheckoutArgs, StartSelfHostedCheckoutResult
    ]
):
    """Start a Checkout for the yearly self-hosted license, for anyone.

    Buyers of a self-hosted license have no account on the hosted service, so
    this is open to guests. Nothing is stored: Stripe makes the customer and the
    subscription once the buyer has paid, and tells us through the webhook, which
    is what issues the license. The name the license is for is asked here, on our
    own page, and travels in the metadata of the subscription, so that Checkout
    only has to ask for what Stripe needs.
    """

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: StartSelfHostedCheckoutArgs,
    ) -> StartSelfHostedCheckoutResult:
        """Execute the command's action."""
        url = await self._ports.stripe_client.create_self_hosted_checkout_session(
            args.licensee_name, args.success_url, args.cancel_url
        )
        return StartSelfHostedCheckoutResult(url=url)
