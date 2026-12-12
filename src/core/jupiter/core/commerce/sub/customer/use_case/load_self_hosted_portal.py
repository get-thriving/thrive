"""Find where a self-hosted buyer manages their subscription."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterGuestReadonlyContext,
    JupiterGuestReadonlyUseCase,
)
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class LoadSelfHostedPortalArgs(UseCaseArgsBase):
    """Load self-hosted portal args."""


@use_case_result
class LoadSelfHostedPortalResult(UseCaseResultBase):
    """Load self-hosted portal result."""

    # Stripe's login page for the customer portal.
    login_url: URL


@secure_class
@guest_readonly_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class LoadSelfHostedPortalUseCase(
    JupiterGuestReadonlyUseCase[LoadSelfHostedPortalArgs, LoadSelfHostedPortalResult]
):
    """Say where someone who bought a self-hosted license goes to manage it.

    A buyer has no account, so Stripe's own login page is the way in: it asks for
    the email they paid with and sends a link to it. The page is the same for
    everyone and holds nothing about anyone, so it is open to guests. It is the
    same address that the license emails carry.

    Where `STRIPE_PORTAL_LOGIN_URL` isn't set this is an error, not an empty
    answer: it is a mistake in how the deployment is set up, which whoever runs
    it has to hear about, and a buyer has nothing to do about it.
    """

    async def _execute(
        self,
        context: JupiterGuestReadonlyContext,
        args: LoadSelfHostedPortalArgs,
    ) -> LoadSelfHostedPortalResult:
        """Execute the command's action."""
        login_url = self._ports.stripe_client.portal_login_url
        if login_url is None:
            raise StripeClient.PortalLoginNotConfiguredError(
                "STRIPE_PORTAL_LOGIN_URL is not set, so there is no login page of the "
                "customer portal to send buyers to"
            )
        return LoadSelfHostedPortalResult(login_url=login_url)
