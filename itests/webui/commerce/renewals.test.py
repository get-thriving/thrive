"""What happens to a subscription as the months go by, which Stripe makes happen.

Time is a Stripe test clock's: the buyer subscribes as usual, and the test then
moves the clock to just after the renewal, so that Stripe makes the invoice and
tries the card, and tells the instance by webhook as it would a month later.
The access state of the user (Licensed, In grace, Read-only) follows the real
clock of the instance, which doesn't move, so what is checked here is what
commerce does about each month: the subscription it shows, and the invoices
(the licenses) it issues.
"""

import re

from playwright.sync_api import Page, expect

from itests.webui.commerce.billing_page import (
    INVOICE_CARDS,
    buy,
    expect_invoices,
    expect_subscription,
    subscription_text,
)
from itests.webui.commerce.conftest import ClockedBuyer
from itests.webui.commerce.sandbox import StripeSandbox
from itests.webui.commerce.stripe_pages import (
    open_portal,
    portal_change_card,
    reload_until,
    return_from_portal,
)

# Stripe's test cards: this one is taken, and then declines every charge.
CARD_DECLINED_WHEN_CHARGED = "4000000000000341"
GOOD_CARD = "4242424242424242"


def _pay_with(page: Page, card: str) -> None:
    """Change the card in the portal, which is the only way for a Checkout subscription.

    Stripe doesn't let the card of a subscription that Checkout made (with Managed
    Payments) be changed by API, only by the customer.
    """
    open_portal(page)
    portal_change_card(page, card)
    return_from_portal(page)


def _renew(sandbox: StripeSandbox, buyer: ClockedBuyer) -> None:
    sandbox.advance_past_renewal(buyer.clock_id, buyer.stripe_customer_id)


def test_webui_commerce_a_subscription_renews_month_after_month(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """The second and the third month are paid, and each is licensed."""
    buy(page, clocked_buyer)
    seen = subscription_text(page)

    for months in (2, 3):
        _renew(stripe_sandbox, clocked_buyer)

        expect_invoices(page, months)
        expect_subscription(page, "Active")
        expect(page.locator(INVOICE_CARDS).first).to_contain_text("Paid")
        # It renews a month further on each time.
        now = subscription_text(page)
        assert now != seen
        seen = now

    expect(page.locator("#billing-state")).to_contain_text("Licensed")


def test_webui_commerce_a_renewal_that_fails_is_shown_and_licenses_nothing(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """The card is declined at the renewal: the subscription says so, no new license."""
    buy(page, clocked_buyer)
    _pay_with(page, CARD_DECLINED_WHEN_CHARGED)

    _renew(stripe_sandbox, clocked_buyer)

    expect_subscription(page, "Payment failed")
    expect_invoices(page, 1)


def test_webui_commerce_a_failed_renewal_is_made_up_by_paying_it(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """With a card that works, what was owed is paid, and the month is licensed."""
    buy(page, clocked_buyer)
    _pay_with(page, CARD_DECLINED_WHEN_CHARGED)
    _renew(stripe_sandbox, clocked_buyer)
    expect_subscription(page, "Payment failed")

    _pay_with(page, GOOD_CARD)
    stripe_sandbox.pay_open_invoices(clocked_buyer.stripe_customer_id)

    expect_subscription(page, "Active")
    expect_invoices(page, 2)
    expect(page.locator("#billing-state")).to_contain_text("Licensed")


def test_webui_commerce_weeks_of_failed_payments_license_nothing_more(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """Stripe tries the card again for a while and then gives up, as its settings say.

    What it does when it gives up (cancel the subscription, or leave it unpaid) is
    set on the Stripe account, so what is checked is only the part that is ours:
    it is not an active subscription any more, and it never bought a license.
    """
    buy(page, clocked_buyer)
    _pay_with(page, CARD_DECLINED_WHEN_CHARGED)
    _renew(stripe_sandbox, clocked_buyer)
    expect_subscription(page, "Payment failed")

    stripe_sandbox.advance_days(clocked_buyer.clock_id, 21)

    reload_until(
        page,
        lambda: expect(
            page.locator("#billing-subscriptions-section")
        ).not_to_contain_text("Active", timeout=2_000),
    )
    expect(page.locator("#billing-subscriptions-section")).to_contain_text(
        re.compile(r"Payment failed|Unpaid|Canceled")
    )
    expect_invoices(page, 1)


def test_webui_commerce_a_subscription_canceled_for_its_period_end_ends_there(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """Canceled on Stripe's side, it shows as ending, and then as over with no renewal."""
    buy(page, clocked_buyer)
    stripe_sandbox.cancel_at_period_end(clocked_buyer.stripe_customer_id)
    expect_subscription(page, "Ends")

    _renew(stripe_sandbox, clocked_buyer)

    expect_subscription(page, "Canceled")
    expect_invoices(page, 1)


def test_webui_commerce_a_subscription_ended_at_once_keeps_the_license_it_was_paid(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """Ended right away on Stripe's side: no refund, so what was paid for stays."""
    buy(page, clocked_buyer)

    stripe_sandbox.cancel_now(clocked_buyer.stripe_customer_id)

    expect_subscription(page, "Canceled")
    expect(page.locator("#billing-state")).to_contain_text("Licensed")
    expect_invoices(page, 1)


def test_webui_commerce_a_refund_takes_the_license_it_paid_for_back(
    page: Page, clocked_buyer: ClockedBuyer, stripe_sandbox: StripeSandbox
) -> None:
    """A full refund of the payment revokes the license that was issued for it."""
    buy(page, clocked_buyer)

    stripe_sandbox.refund_latest_charge(clocked_buyer.stripe_customer_id)

    reload_until(
        page,
        lambda: expect(page.locator(INVOICE_CARDS).first).to_contain_text(
            "Refunded", timeout=2_000
        ),
    )
    expect(page.locator("#billing-state")).not_to_contain_text("Licensed")
