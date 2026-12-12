"""A subscriber manages their subscription on Stripe's portal, and comes back.

The portal is Stripe's page, reached from Billing with "Manage billing", and
everything it does reaches the instance by webhook. What is checked is the
portal doing what it says, and Billing showing what it did.
"""

import re

import pytest
from playwright.sync_api import Page, expect

from itests.webui.commerce.billing_page import (
    PLAN_NAMES,
    buy,
    expect_invoices,
    expect_subscription,
)
from itests.webui.commerce.conftest import HostedBuyer
from itests.webui.commerce.stripe_pages import (
    open_portal,
    portal_cancel_subscription,
    portal_change_card,
    portal_keep_subscription,
    portal_open_history,
    portal_open_plan,
    portal_open_wallet,
    portal_switch_plan,
    return_from_portal,
)

_PORTAL_NAMES = {"monthly": "Monthly", "yearly": "Annual"}


def test_webui_commerce_the_portal_shows_the_plan_the_card_and_the_invoice(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """What was bought is what the portal lists, for the email it was bought with."""
    buy(page, hosted_buyer)

    open_portal(page)

    # The price is the plan's with the tax on it, which is the buyer's to pay.
    body = page.locator("body")
    expect(body).to_contain_text("Monthly")
    expect(body).to_contain_text(re.compile(r"\$\d+\.\d\d"))
    expect(body).to_contain_text(re.compile(r"Visa[^\n]*4242"))
    portal_open_history(page)
    expect(body).to_contain_text("Paid")
    portal_open_wallet(page)
    expect(body).to_contain_text(hosted_buyer.user.email)


def test_webui_commerce_canceling_in_the_portal_ends_the_subscription_with_its_period(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """The buyer keeps what they paid for, and Billing says when it ends."""
    buy(page, hosted_buyer)

    open_portal(page)
    portal_cancel_subscription(page)
    expect(page.locator("body")).to_contain_text("Cancels")
    return_from_portal(page)

    expect_subscription(page, "Ends")
    expect(page.locator("#billing-next-step")).to_contain_text(
        "will end at the end of the period you paid for"
    )
    expect(page.locator("#billing-state")).to_contain_text("Licensed")
    # Nothing was refunded, and nothing is offered to buy a second time.
    expect_invoices(page, 1)
    expect(page.locator("#billing-subscribe-monthly")).to_have_count(0)


def test_webui_commerce_changing_one_s_mind_after_canceling_renews_the_subscription(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """Cancel, see it on Billing, then go back to the portal and keep it."""
    buy(page, hosted_buyer)
    open_portal(page)
    portal_cancel_subscription(page)
    return_from_portal(page)
    expect_subscription(page, "Ends")

    open_portal(page)
    portal_keep_subscription(page)
    return_from_portal(page)

    expect_subscription(page, "Renews")
    expect(page.locator("#billing-next-step")).to_contain_text(
        "Your subscription is active"
    )
    expect(page.locator("#billing-state")).to_contain_text("Licensed")


@pytest.mark.parametrize(
    ("bought", "switched_to"), [("monthly", "yearly"), ("yearly", "monthly")]
)
def test_webui_commerce_switching_plans_in_the_portal_keeps_the_buyer_licensed(
    page: Page, hosted_buyer: HostedBuyer, bought: str, switched_to: str
) -> None:
    """A new plan starts at once, and the change is licensed as a payment is.

    It is invoiced when it is made (`proration_behavior` of the portal), and the
    invoice is made of prorations only: a credit for what was left of the old plan,
    and a charge for the new one. That charge is what is licensed, so there is a
    second license, which Billing lists beside the first.
    """
    buy(page, hosted_buyer, bought)

    open_portal(page)
    portal_switch_plan(page, _PORTAL_NAMES[switched_to])
    return_from_portal(page)

    expect_subscription(page, PLAN_NAMES[switched_to])
    expect_invoices(page, 2)
    expect(page.locator("#billing-state")).to_contain_text("Licensed")


def test_webui_commerce_a_card_added_in_the_portal_is_the_one_paid_with(
    page: Page, hosted_buyer: HostedBuyer
) -> None:
    """The portal takes a second card, and makes it the default one."""
    buy(page, hosted_buyer)

    open_portal(page)
    portal_change_card(page, "5555555555554444")

    portal_open_plan(page)
    expect(page.locator("body")).to_contain_text(re.compile(r"Mastercard[^\n]*4444"))
    portal_open_wallet(page)
    expect(page.locator("body")).to_contain_text("Default")
    return_from_portal(page)
    expect_subscription(page, "Active")
