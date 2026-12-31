"""Tests for the cron that brings commerce up to date with Stripe: licenses, emails and stamps."""

from typing import Any

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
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
    NOW,
    CommerceWorld,
    context_at,
    days,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import (
    SELF_HOSTED_SUBSCRIPTION_ID,
    renewal,
    self_hosted_purchase,
    sync,
)
from jupiter.core.commerce.testing.stripe_events import ORIGIN, OTHER_ORIGIN


def _with_origin(
    snapshot: StripeSubscriptionSnapshot, origin: StripeOrigin
) -> StripeSubscriptionSnapshot:
    """What Stripe says of a subscription, when it says it came from there."""
    return StripeSubscriptionSnapshot(
        subscription_id=snapshot.subscription_id,
        customer_id=snapshot.customer_id,
        status=snapshot.status,
        price_lookup_key=snapshot.price_lookup_key,
        current_period_end=snapshot.current_period_end,
        cancel_at_period_end=snapshot.cancel_at_period_end,
        licensee_name=snapshot.licensee_name,
        origin=origin,
    )


def _stamped_snapshots(
    w: CommerceWorld,
    customer: Customer,
    subscription: Subscription,
    *,
    customer_origin: Any,
) -> None:
    """Say, in the fake Stripe, who made the customer, and that the subscription is ours."""
    w.stripe.customers[customer.stripe_customer_id] = StripeCustomerSnapshot(
        customer_id=customer.stripe_customer_id,
        email=customer.email,
        name="Ada Lovelace",
        origin=customer_origin,
    )
    w.stripe.subscriptions[subscription.stripe_subscription_id] = _with_origin(
        w.stripe.subscriptions[subscription.stripe_subscription_id], ORIGIN
    )


def test_the_cron_issues_what_the_webhook_missed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert len(await w.all_issued()) == 1
        assert len(await w.installed_for(user)) == 1

        # Running it again, an hour later, does nothing more.
        await sync(w)
        assert len(await w.all_issued()) == 1

    run_in_commerce_world(scenario)


def test_one_subscription_failing_does_not_stop_the_others() -> None:
    async def scenario(w: CommerceWorld) -> None:
        broken = StripeSubscriptionId("sub_Broken")
        user = await w.user()
        other = await w.user()
        await w.subscription(await w.customer(user), stripe_id=broken)
        fine = await w.subscription(await w.customer(other))
        w.stripe.fail_for = {broken}
        w.stripe.open_subscription_ids = [broken, fine.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert await w.installed_for(user) == []
        assert len(await w.installed_for(other)) == 1

    run_in_commerce_world(scenario)


def test_a_subscription_that_is_not_ours_is_left_alone_by_the_cron() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)
        foreign = StripeSubscriptionId("sub_Foreign")
        w.stripe.subscriptions[foreign] = StripeSubscriptionSnapshot(
            subscription_id=foreign,
            customer_id=customer.stripe_customer_id,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key=None,
            current_period_end=days(30),
            cancel_at_period_end=False,
            licensee_name=None,
            origin=None,
        )
        w.stripe.open_subscription_ids = [foreign]
        w.stripe.invoices = [invoice(1, 0, 30, subscription="sub_Foreign")]

        await sync(w)

        assert await w.all_issued() == []
        assert await w.subscriptions.find_by_stripe_subscription_id(foreign) is None

    run_in_commerce_world(scenario)


def test_a_subscription_of_another_deployment_is_left_alone_by_the_cron() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)
        theirs = StripeSubscriptionId("sub_Theirs")
        w.stripe.subscriptions[theirs] = StripeSubscriptionSnapshot(
            subscription_id=theirs,
            customer_id=customer.stripe_customer_id,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
            current_period_end=days(30),
            cancel_at_period_end=False,
            licensee_name=None,
            origin=OTHER_ORIGIN,
        )
        mine = await w.subscription(customer)
        w.stripe.open_subscription_ids = [theirs, mine.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert await w.subscriptions.find_by_stripe_subscription_id(theirs) is None
        assert len(await w.installed_for(user)) == 1

    run_in_commerce_world(scenario)


def test_a_self_hosted_license_is_emailed_to_its_buyer_when_it_is_issued() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)

        await sync(w)

        issued = (await w.all_issued())[0]
        assert len(w.email.sent) == 1
        message = w.email.sent[0]
        assert message.to == "ada@example.com"
        assert message.subject == "Your Thrive license"
        assert [a.file_name for a in message.attachments] == [
            f"thrive-{days(365).as_date()}.thrive-license"
        ]
        assert message.attachments[0].text == str(issued.token)
        assert "The Smiths" in message.html
        assert "https://billing.stripe.test/login" in message.html
        assert issued.last_emailed_at == NOW

        # An hour later, with nothing new, nothing is sent again.
        await sync(w)
        assert len(w.email.sent) == 1

    run_in_commerce_world(scenario)


def test_the_name_on_the_license_is_escaped_in_the_email() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w, licensee="<b>Smiths</b> & Co")

        await sync(w)

        html = w.email.sent[0].html
        assert "<b>Smiths</b>" not in html
        assert "&lt;b&gt;Smiths&lt;/b&gt; &amp; Co" in html

    run_in_commerce_world(scenario)


def test_the_email_leaves_out_the_portal_when_there_is_no_login_page() -> None:
    async def scenario(w: CommerceWorld) -> None:
        w.stripe.portal_url = None
        await self_hosted_purchase(w)

        await sync(w)

        assert "billing portal" not in w.email.sent[0].html
        assert len(w.email.sent[0].attachments) == 1

    run_in_commerce_world(scenario)


def test_a_hosted_license_is_installed_and_not_emailed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert len(await w.installed_for(user)) == 1
        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_an_email_that_failed_is_sent_by_the_next_sync() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)
        w.email.failing = True

        await sync(w)

        issued = (await w.all_issued())[0]
        assert issued.last_emailed_at is None
        assert w.email.sent == []

        w.email.failing = False
        await sync(w)

        assert len(w.email.sent) == 1
        assert (await w.all_issued())[0].last_emailed_at == NOW

    run_in_commerce_world(scenario)


def test_a_renewal_is_emailed_as_a_file_of_its_own() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)
        await sync(w)
        w.stripe.invoices.append(renewal())

        await sync(w)

        assert len(w.email.sent) == 2
        first, second = w.email.sent
        assert first.attachments[0].file_name != second.attachments[0].file_name
        assert second.attachments[0].file_name == (
            f"thrive-{days(730).as_date()}.thrive-license"
        )
        assert first.attachments[0].text != second.attachments[0].text

    run_in_commerce_world(scenario)


def test_only_the_latest_of_several_waiting_licenses_is_sent_and_all_are_marked() -> (
    None
):
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)
        w.email.failing = True
        await sync(w)
        w.stripe.invoices.append(renewal())
        w.email.failing = False

        await sync(w)

        issued = await w.all_issued()
        assert len(issued) == 2
        assert len(w.email.sent) == 1
        latest = max(issued, key=lambda i: i.ends_at)
        assert w.email.sent[0].attachments[0].text == str(latest.token)
        assert all(i.last_emailed_at is not None for i in issued)

    run_in_commerce_world(scenario)


def test_a_revoked_license_is_not_emailed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))

        await sync(w)

        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_a_buyer_stripe_has_no_email_for_is_not_emailed() -> None:
    async def scenario(w: CommerceWorld) -> None:
        customer = await w.customers.create(
            Customer.new_customer(
                context_at(days(-50)),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                stripe_customer_id=StripeCustomerId("cus_NoEmail"),
                user_ref_id=None,
                email=None,
                stripe_name=None,
            )
        )
        await w.subscription(
            customer,
            PriceLookupKey.SELFHOSTED_YEARLY,
            stripe_id=SELF_HOSTED_SUBSCRIPTION_ID,
        )
        w.stripe.open_subscription_ids = [SELF_HOSTED_SUBSCRIPTION_ID]
        w.stripe.invoices = [
            invoice(1, 0, 365, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))
        ]

        await sync(w)

        assert len(await w.all_issued()) == 1
        assert w.email.sent == []

    run_in_commerce_world(scenario)


def test_a_customer_without_a_stamp_is_stamped_in_stripe() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await w.subscription(await w.customer(None))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert len(w.stripe.stamped_customers) == 1
        assert w.stripe.stamped_subscriptions == [subscription.stripe_subscription_id]

    run_in_commerce_world(scenario)


def test_an_invoice_without_a_stamp_is_stamped_in_stripe() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30), invoice(2, -30, 0, origin=ORIGIN)]

        await sync(w)

        assert w.stripe.stamped_invoices == [StripeInvoiceId("in_1")]

    run_in_commerce_world(scenario)


def test_what_already_has_a_stamp_is_not_stamped_again() -> None:
    async def scenario(w: CommerceWorld) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        _stamped_snapshots(w, customer, subscription, customer_origin=ORIGIN)
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert w.stripe.stamped_customers == []
        assert w.stripe.stamped_subscriptions == []

    run_in_commerce_world(scenario)


def test_a_customer_of_another_deployment_is_not_stamped() -> None:
    async def scenario(w: CommerceWorld) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        _stamped_snapshots(w, customer, subscription, customer_origin=OTHER_ORIGIN)
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]

        await sync(w)

        assert w.stripe.stamped_customers == []

    run_in_commerce_world(scenario)


def test_a_subscription_of_another_deployment_is_not_stamped() -> None:
    async def scenario(w: CommerceWorld) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        w.stripe.subscriptions[subscription.stripe_subscription_id] = _with_origin(
            w.stripe.subscriptions[subscription.stripe_subscription_id], OTHER_ORIGIN
        )
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]

        await sync(w)

        assert w.stripe.stamped_customers == []
        assert w.stripe.stamped_subscriptions == []

    run_in_commerce_world(scenario)


def test_a_stamp_that_fails_does_not_stop_the_license() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.stamp_fails = True
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await sync(w)

        assert len(await w.all_issued()) == 1

    run_in_commerce_world(scenario)
