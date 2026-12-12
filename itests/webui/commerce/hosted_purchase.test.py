"""A user of a hosted instance buys a subscription, through Stripe's own pages.

The whole way, on an instance that sells (`--hosting hosted-global --stripe`):
Billing, the Checkout that Stripe hosts, paid with a test card, back to Billing,
and the license that arrives by webhook. What is checked is what the buyer sees.
Stripe's pages are Stripe's, found by what they say (`stripe_pages.py`).
"""

import re

import pytest
from playwright.sync_api import Page, expect

from itests.helpers import wait_for_hydration
from itests.webui.commerce.billing_page import (
    PLAN_NAMES,
    open_billing,
    start_checkout,
)
from itests.webui.commerce.conftest import HostedBuyer
from itests.webui.commerce.stripe_pages import (
    BILLING,
    CARD_THAT_IS_DECLINED,
    STRIPE_TIMEOUT_MS,
    expect_billing_state,
    pay_on_checkout,
    reload_until,
    wait_for_portal_home,
    wait_for_return_to,
)


def test_webui_commerce_billing_offers_a_plan_to_someone_on_a_trial(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """A new user is on a trial, and is offered both plans and no portal."""
    open_billing(page, hosted_buyer)

    expect(page.locator("#billing-state")).to_contain_text("Trial")
    expect(page.locator("#billing-subscribe-monthly")).to_be_visible()
    expect(page.locator("#billing-subscribe-yearly")).to_be_visible()
    expect(page.locator("#billing-manage")).to_have_count(0)
    expect(page.locator("#billing-subscriptions-empty")).to_be_visible()
    expect(page.locator("#billing-invoices-empty")).to_be_visible()


@pytest.mark.parametrize("plan", ["monthly", "yearly"])
def test_webui_commerce_a_purchase_makes_the_user_licensed(
    page: Page, hosted_buyer: HostedBuyer, plan: str
) -> None:
    """Pay on Stripe's Checkout, and come back licensed, with the subscription."""
    open_billing(page, hosted_buyer)

    start_checkout(page, plan)
    pay_on_checkout(page, email=hosted_buyer.user.email)
    wait_for_return_to(page, "checkout=success")

    expect(page.locator("#billing-subscribed")).to_be_visible()
    expect_billing_state(page, "Licensed")
    # What the webhook brought: the subscription, and what was paid for.
    reload_until(
        page,
        lambda: expect(page.locator("#billing-subscriptions-section")).to_contain_text(
            PLAN_NAMES[plan], timeout=2_000
        ),
    )
    expect(page.locator("#billing-subscriptions-section")).to_contain_text("Active")
    expect(page.locator("#billing-subscriptions-section")).to_contain_text("Renews")
    reload_until(
        page,
        lambda: expect(page.locator("#billing-invoices-section")).to_contain_text(
            "Paid", timeout=2_000
        ),
    )
    expect(page.locator("#billing-customer-email")).to_have_value(
        hosted_buyer.user.email
    )
    # Subscribing again is not offered: there is something to manage instead.
    expect(page.locator("#billing-subscribe-monthly")).to_have_count(0)
    expect(page.locator("#billing-manage")).to_be_visible()


def test_webui_commerce_backing_out_of_checkout_charges_nothing(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """Going back from Stripe's Checkout lands on Billing, still on the trial."""
    open_billing(page, hosted_buyer)
    start_checkout(page, "monthly")

    # The arrow at the top of Checkout, which goes to the cancel URL we gave.
    page.get_by_test_id("business-link").or_(
        page.get_by_role("link", name=re.compile(r"back|return", re.IGNORECASE))
    ).first.click()
    wait_for_return_to(page, "checkout=canceled")

    expect(page.locator("#billing-canceled")).to_contain_text("Nothing was charged")
    expect(page.locator("#billing-state")).to_contain_text("Trial")
    expect(page.locator("#billing-subscriptions-empty")).to_be_visible()


def test_webui_commerce_a_declined_card_keeps_the_buyer_on_checkout(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """A card that is declined says so on Stripe's page, and nothing is bought."""
    open_billing(page, hosted_buyer)
    start_checkout(page, "monthly")

    pay_on_checkout(page, card=CARD_THAT_IS_DECLINED, email=hosted_buyer.user.email)

    expect(page.locator("body")).to_contain_text(
        re.compile(r"declined", re.IGNORECASE), timeout=STRIPE_TIMEOUT_MS
    )
    assert "checkout.stripe.com" in page.url

    # Nothing was bought: Billing is as it was.
    page.goto(BILLING)
    wait_for_hydration(page)
    expect(page.locator("#billing-state")).to_contain_text("Trial")
    expect(page.locator("#billing-subscriptions-empty")).to_be_visible()


def test_webui_commerce_manage_billing_opens_stripes_portal(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """Someone who subscribes manages it on Stripe's portal, and comes back."""
    open_billing(page, hosted_buyer)
    start_checkout(page, "monthly")
    pay_on_checkout(page, email=hosted_buyer.user.email)
    wait_for_return_to(page, "checkout=success")
    expect_billing_state(page, "Licensed")

    page.locator("#billing-manage").click()

    page.wait_for_url(
        re.compile(r"^https://billing\.stripe\.com/.*"), timeout=STRIPE_TIMEOUT_MS
    )
    # The portal opens on its Overview, with the plan that was bought.
    wait_for_portal_home(page)
    expect(page.get_by_role("region", name="Active plans")).to_contain_text("Monthly")
