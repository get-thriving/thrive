"""Tests for a user starting to pay for Thrive."""

from typing import Any

import pytest
from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.customer.checkout_destination import CheckoutDestination
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.use_case.create_checkout_session import (
    CreateCheckoutSessionArgs,
    CreateCheckoutSessionUseCase,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    days,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import commerce_ports, logged_in_at_now
from jupiter.core.commerce.testing.stripe_events import ORIGIN
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.users.root import User
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


def _checkout_args(
    key: PriceLookupKey = PriceLookupKey.HOSTED_MONTHLY,
) -> CreateCheckoutSessionArgs:
    return CreateCheckoutSessionArgs(
        price_lookup_key=key,
        success_url=SystemUrl("https://app.example.com/account?paid=1"),
        cancel_url=SystemUrl("https://app.example.com/account"),
        portal_return_url=SystemUrl("https://app.example.com/billing"),
    )


def _at_stripe(
    w: CommerceWorld,
    customer: Customer,
    status: SubscriptionStatus,
    stripe_id: str = "sub_AtStripe",
) -> None:
    """A subscription Stripe has, whether or not the mirror has heard of it."""
    subscription_id = StripeSubscriptionId(stripe_id)
    w.stripe.subscriptions[subscription_id] = StripeSubscriptionSnapshot(
        subscription_id=subscription_id,
        customer_id=customer.stripe_customer_id,
        status=status,
        price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
        current_period_end=days(30),
        cancel_at_period_end=False,
        licensee_name=None,
        origin=ORIGIN,
    )
    w.stripe.open_subscription_ids.append(subscription_id)


async def _checkout(
    w: CommerceWorld, user: User, args: CreateCheckoutSessionArgs
) -> Any:
    use_case = object.__new__(CreateCheckoutSessionUseCase)
    use_case._ports = commerce_ports(w)  # type: ignore[misc]
    return await use_case._perform_mutation(
        NoOpProgressReporter(), logged_in_at_now(user), args
    )


def test_a_user_who_subscribes_for_the_first_time_becomes_a_customer_and_goes_to_checkout() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        result = await _checkout(w, user, _checkout_args(PriceLookupKey.HOSTED_YEARLY))

        assert result.destination == CheckoutDestination.CHECKOUT
        assert str(result.url) == "https://checkout.stripe.test/session"
        customer = await w.customers.find_by_user_ref_id(user.ref_id)
        assert customer is not None
        assert customer.user_ref_id == user.ref_id
        assert w.stripe.created_customers == [
            (str(user.email_address), "Ada Lovelace", user.ref_id)
        ]
        assert w.stripe.checkouts == [
            {
                "customer_id": customer.stripe_customer_id,
                "price_lookup_key": PriceLookupKey.HOSTED_YEARLY,
                "customer_ref_id": customer.ref_id,
                "licensee_name": LicenseeName("Ada Lovelace"),
                "success_url": "https://app.example.com/account?paid=1",
                "cancel_url": "https://app.example.com/account",
                "previous_session_id": None,
            }
        ]

    run_in_commerce_world(scenario)


def test_a_customer_is_made_once() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        await _checkout(w, user, _checkout_args())
        await _checkout(w, user, _checkout_args())

        assert len(w.stripe.created_customers) == 1
        assert len(w.stripe.checkouts) == 2
        assert (
            len(await w.customers.find_all(parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID))
            == 1
        )

    run_in_commerce_world(scenario)


@pytest.mark.parametrize(
    "status",
    [
        SubscriptionStatus.ACTIVE,
        SubscriptionStatus.TRIALING,
        SubscriptionStatus.PAST_DUE,
        SubscriptionStatus.UNPAID,
    ],
)
def test_a_user_who_already_has_a_hosted_subscription_is_sent_to_the_portal(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)
        _at_stripe(w, customer, status)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.PORTAL
        assert str(result.url) == "https://billing.stripe.test/session"
        assert w.stripe.checkouts == []
        assert w.stripe.portals == [
            (customer.stripe_customer_id, "https://app.example.com/billing")
        ]

    run_in_commerce_world(scenario)


@pytest.mark.parametrize(
    "status",
    [SubscriptionStatus.CANCELED, SubscriptionStatus.INCOMPLETE_EXPIRED],
)
def test_a_user_whose_subscription_ended_can_subscribe_again(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)
        _at_stripe(w, customer, status)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.CHECKOUT

    run_in_commerce_world(scenario)


def test_the_mirror_being_behind_stripe_does_not_stop_someone_subscribing_again() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        # Canceled at Stripe, which the mirror has not heard of yet.
        await w.subscription(await w.customer(user), status=SubscriptionStatus.ACTIVE)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.CHECKOUT

    run_in_commerce_world(scenario)


def test_open_checkouts_are_ended_before_stripe_is_asked_what_was_bought() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        await w.customer(user)
        w.stripe.previous_session_id = StripeCheckoutSessionId("cs_test_Before")

        await _checkout(w, user, _checkout_args())

        assert w.stripe.calls == [
            "expire_checkouts",
            "list_subscriptions",
            "create_checkout",
        ]
        assert w.stripe.checkouts[0]["previous_session_id"] == StripeCheckoutSessionId(
            "cs_test_Before"
        )

    run_in_commerce_world(scenario)


def test_a_second_checkout_started_at_the_same_moment_says_to_try_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        w.stripe.checkout_in_progress = True

        with pytest.raises(InputValidationError, match="already being started"):
            await _checkout(w, user, _checkout_args())

    run_in_commerce_world(scenario)


def test_a_license_for_an_instance_cannot_be_bought_as_a_user() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        with pytest.raises(InputValidationError, match="hosted"):
            await _checkout(w, user, _checkout_args(PriceLookupKey.SELFHOSTED_YEARLY))

        assert w.stripe.created_customers == []

    run_in_commerce_world(scenario)


def test_a_name_too_long_for_a_license_leaves_the_license_unnamed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user(name="Ada " * 60)

        await _checkout(w, user, _checkout_args())

        assert w.stripe.checkouts[0]["licensee_name"] is None

    run_in_commerce_world(scenario)
