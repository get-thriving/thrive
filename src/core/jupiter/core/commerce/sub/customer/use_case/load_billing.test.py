"""Tests for the billing page of a user."""

from jupiter.core.commerce.sub.customer.use_case.load_billing import (
    LoadBillingArgs,
    LoadBillingUseCase,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import read_as


def test_billing_is_empty_for_a_user_who_never_started_a_checkout() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        result = await read_as(w, LoadBillingUseCase, user, LoadBillingArgs())

        assert result.customer is None
        assert result.subscriptions == []
        assert result.invoices == []

    run_in_commerce_world(scenario)


def test_billing_has_what_the_user_bought_and_nobody_elses() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        other = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        other_subscription = await w.subscription(
            await w.customer(other), stripe_id=StripeSubscriptionId("sub_Other")
        )
        w.stripe.invoices = [invoice(2, 0, 30)]
        await w.reconcile(other_subscription)

        result = await read_as(w, LoadBillingUseCase, user, LoadBillingArgs())

        assert result.customer is not None
        assert str(result.customer.email) == "ada@example.com"
        assert [found.ref_id for found in result.subscriptions] == [subscription.ref_id]
        assert [found.stripe_invoice_id for found in result.invoices] == [
            StripeInvoiceId("in_1")
        ]

    run_in_commerce_world(scenario)
