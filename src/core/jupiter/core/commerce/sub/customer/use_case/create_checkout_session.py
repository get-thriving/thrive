"""Start a subscription to hosted Thrive, or send the subscriber to manage theirs."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.ensure_user_customer import (
    EnsureUserCustomerService,
)
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.checkout_destination import (
    CheckoutDestination,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.licensee_name import LicenseeName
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
class CreateCheckoutSessionArgs(UseCaseArgsBase):
    """Create checkout session args."""

    price_lookup_key: PriceLookupKey
    # Where Stripe sends the person once they paid, or changed their mind. The
    # web UI builds them from its own address, since the WebAPI doesn't know it.
    success_url: SystemUrl
    cancel_url: SystemUrl
    # Where the portal sends them back to, for someone who turns out to have a
    # subscription already: neither of the above, as nothing was bought or left.
    portal_return_url: SystemUrl


@use_case_result
class CreateCheckoutSessionResult(UseCaseResultBase):
    """Create checkout session result."""

    destination: CheckoutDestination
    # The page to send the person to.
    url: URL


@secure_class
@mutation_use_case(only_for_globally=[JupiterCommerceBackend.STRIPE])
class CreateCheckoutSessionUseCase(
    JupiterLoggedInMutationUseCase[
        CreateCheckoutSessionArgs, CreateCheckoutSessionResult
    ]
):
    """Start a Checkout for a hosted subscription, for the user who asks.

    It is open to a user whose account is read-only, since paying is how they
    get out of it. The user becomes a customer the first time, which is what ties
    what they pay to them. A user who already has a subscription that is not
    over is sent to the customer portal instead, where they can change plan or
    cancel, so nobody pays twice for the same thing.

    To hold to that, Stripe is asked, not the mirror, which only learns of a
    payment when its webhook arrives. The Checkouts the user left open are ended
    first, so that none of them can be paid after Stripe was asked, and the new
    one is made so that requests arriving together don't make two.
    """

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: CreateCheckoutSessionArgs,
    ) -> CreateCheckoutSessionResult:
        """Execute the command's action."""
        if args.price_lookup_key.channel != LicenseChannel.HOSTED:
            raise InputValidationError(
                "Only the hosted plans can be bought here. A license for an "
                "instance is bought on the store."
            )
        ctx = context.domain_context
        customer = await EnsureUserCustomerService(
            self._ports.domain_storage_engine, self._ports.stripe_client
        ).do_it(ctx, context.user)

        stripe_client = self._ports.stripe_client
        # In this order: once nothing can be paid any more, what Stripe has is
        # all there is.
        previous_session_id = await stripe_client.expire_open_checkout_sessions(
            customer.stripe_customer_id
        )
        if await self._has_a_live_subscription(customer.stripe_customer_id):
            return CreateCheckoutSessionResult(
                destination=CheckoutDestination.PORTAL,
                url=await stripe_client.create_portal_session(
                    customer.stripe_customer_id, args.portal_return_url
                ),
            )

        try:
            licensee_name: LicenseeName | None = LicenseeName(str(context.user.name))
        except InputValidationError:
            licensee_name = None
        try:
            url = await stripe_client.create_checkout_session(
                customer.stripe_customer_id,
                args.price_lookup_key,
                customer.ref_id,
                licensee_name,
                args.success_url,
                args.cancel_url,
                previous_session_id,
            )
        except StripeClient.CheckoutInProgressError:
            raise InputValidationError(
                "A checkout is already being started. Try again in a moment."
            ) from None
        return CreateCheckoutSessionResult(
            destination=CheckoutDestination.CHECKOUT, url=url
        )

    async def _has_a_live_subscription(self, customer_id: StripeCustomerId) -> bool:
        """Whether Stripe has a subscription of the customer that is not over."""
        stripe_client = self._ports.stripe_client
        for subscription_id in await stripe_client.list_open_subscription_ids(
            customer_id
        ):
            subscription = await stripe_client.retrieve_subscription(subscription_id)
            if not subscription.status.is_over:
                return True
        return False
