"""Tests for someone with no account starting to buy a self-hosted license."""

from jupiter.core.commerce.sub.customer.use_case.start_self_hosted_checkout import (
    StartSelfHostedCheckoutArgs,
    StartSelfHostedCheckoutUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    CommerceWorld,
    context_at,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import guest_mutation_use_case
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.config import JupiterGuestMutationContext
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


def test_starting_a_self_hosted_checkout_asks_stripe_for_a_session() -> None:
    async def scenario(w: CommerceWorld) -> None:
        use_case = guest_mutation_use_case(StartSelfHostedCheckoutUseCase, w)

        result = await use_case._execute(
            NoOpProgressReporter(),
            JupiterGuestMutationContext(
                auth_token=None, domain_context=context_at(NOW)
            ),
            StartSelfHostedCheckoutArgs(
                licensee_name=LicenseeName("The Smiths"),
                success_url=SystemUrl(
                    "https://app.example.com/app/public/store/self-hosted/success"
                ),
                cancel_url=SystemUrl(
                    "https://app.example.com/app/public/store/self-hosted"
                ),
            ),
        )

        assert str(result.url) == "https://checkout.stripe.test/self-hosted"
        assert w.stripe.self_hosted_checkouts == [
            (
                "The Smiths",
                "https://app.example.com/app/public/store/self-hosted/success",
                "https://app.example.com/app/public/store/self-hosted",
            )
        ]
        # Nothing is stored until Stripe says someone paid.
        assert (
            await w.customers.find_all_by_email(EmailAddress("ada@example.com")) == []
        )

    run_in_commerce_world(scenario)
