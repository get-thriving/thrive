"""Start a subscription to hosted Thrive, or send the subscriber to manage theirs."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.service.ensure_user_customer import (
    EnsureUserCustomerService,
)
from jupiter.core.commerce.sub.customer.checkout_destination import (
    CheckoutDestination,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import SubscriptionRepository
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
    what they pay to them. A user who already has a hosted subscription that is
    not over is sent to the customer portal instead, where they can change plan
    or cancel, so nobody pays twice for the same thing.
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

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            subscriptions = await uow.get(SubscriptionRepository).find_all_for_customer(
                customer.ref_id
            )
        if any(
            subscription.channel == LicenseChannel.HOSTED
            and not subscription.status.is_over
            for subscription in subscriptions
        ):
            # The person comes back to where they would have after cancelling.
            return CreateCheckoutSessionResult(
                destination=CheckoutDestination.PORTAL,
                url=await self._ports.stripe_client.create_portal_session(
                    customer.stripe_customer_id, args.cancel_url
                ),
            )

        try:
            licensee_name: LicenseeName | None = LicenseeName(str(context.user.name))
        except InputValidationError:
            licensee_name = None
        return CreateCheckoutSessionResult(
            destination=CheckoutDestination.CHECKOUT,
            url=await self._ports.stripe_client.create_checkout_session(
                customer.stripe_customer_id,
                args.price_lookup_key,
                customer.ref_id,
                licensee_name,
                args.success_url,
                args.cancel_url,
            ),
        )
