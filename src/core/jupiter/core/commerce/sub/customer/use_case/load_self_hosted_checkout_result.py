"""See how a purchase of a self-hosted license went, and get the file."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.sub.customer.self_hosted_checkout_state import (
    SelfHostedCheckoutState,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.issued_license.license_file import LicenseFile
from jupiter.core.commerce.sub.issued_license.root import IssuedLicenseRepository
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import SubscriptionRepository
from jupiter.core.config import (
    JupiterGuestReadonlyContext,
    JupiterGuestReadonlyUseCase,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.secure import secure_class
from jupiter.framework.use_case import guest_readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class LoadSelfHostedCheckoutResultArgs(UseCaseArgsBase):
    """Load self-hosted checkout result args."""

    checkout_session_id: StripeCheckoutSessionId


@use_case_result
class LoadSelfHostedCheckoutResultResult(UseCaseResultBase):
    """Load self-hosted checkout result result."""

    state: SelfHostedCheckoutState
    # Only when the state is ready.
    license_file: LicenseFile | None


@secure_class
@guest_readonly_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class LoadSelfHostedCheckoutResultUseCase(
    JupiterGuestReadonlyUseCase[
        LoadSelfHostedCheckoutResultArgs, LoadSelfHostedCheckoutResultResult
    ]
):
    """Say how a self-hosted purchase went, and hand over the license when it is in.

    It is for the page Stripe sends the buyer back to, which has the id of the
    Checkout session in its address. Whoever has that id is who paid, so it is
    what the license is given against, as no one has an account. Stripe is asked
    about the session, and only one that this deployment made, for the
    self-hosted price, is answered: anything else is not found.

    The license is issued when Stripe's webhook has been handled, a moment after
    the buyer is sent back, so until then the answer is `waiting`, and the page
    asks again. This never issues anything itself.
    """

    async def _execute(
        self,
        context: JupiterGuestReadonlyContext,
        args: LoadSelfHostedCheckoutResultArgs,
    ) -> LoadSelfHostedCheckoutResultResult:
        """Execute the command's action."""
        stripe_client = self._ports.stripe_client
        session = await stripe_client.retrieve_checkout_session(
            args.checkout_session_id
        )
        if (
            session is None
            or session.price_lookup_key != PriceLookupKey.SELFHOSTED_YEARLY
            or session.origin != stripe_client.origin
        ):
            raise InputValidationError("This checkout can't be found")
        if not session.is_paid:
            return LoadSelfHostedCheckoutResultResult(
                state=SelfHostedCheckoutState.NOT_PAID, license_file=None
            )
        if session.subscription_id is None:
            return LoadSelfHostedCheckoutResultResult(
                state=SelfHostedCheckoutState.WAITING, license_file=None
            )

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            subscription = await uow.get(
                SubscriptionRepository
            ).find_by_stripe_subscription_id(session.subscription_id)
            if subscription is None:
                return LoadSelfHostedCheckoutResultResult(
                    state=SelfHostedCheckoutState.WAITING, license_file=None
                )
            issued_licenses = await uow.get(
                IssuedLicenseRepository
            ).find_all_for_subscription(subscription.ref_id)
        if len(issued_licenses) == 0:
            return LoadSelfHostedCheckoutResultResult(
                state=SelfHostedCheckoutState.WAITING, license_file=None
            )
        in_force = [
            issued_license
            for issued_license in issued_licenses
            if not issued_license.is_revoked
        ]
        if len(in_force) == 0:
            return LoadSelfHostedCheckoutResultResult(
                state=SelfHostedCheckoutState.REFUNDED, license_file=None
            )
        latest = max(in_force, key=lambda issued_license: issued_license.ends_at)
        return LoadSelfHostedCheckoutResultResult(
            state=SelfHostedCheckoutState.READY,
            license_file=LicenseFile.from_issued_license(
                latest, subscription.licensee_name
            ),
        )
