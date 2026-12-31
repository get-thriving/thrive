"""Billing, as the buyer uses it: logging in, buying, and reading what it says."""

import re
from typing import Final

from playwright.sync_api import Page, expect

from itests.helpers import log_in, wait_for_hydration
from itests.webui.commerce.conftest import HostedBuyer
from itests.webui.commerce.stripe_pages import (
    BILLING,
    expect_billing_state,
    pay_on_checkout,
    reload_until,
    wait_for_checkout,
    wait_for_return_to,
)

PLAN_BUTTONS: Final[dict[str, str]] = {
    "monthly": "#billing-subscribe-monthly",
    "yearly": "#billing-subscribe-yearly",
}
PLAN_NAMES: Final[dict[str, str]] = {
    "monthly": "Hosted, monthly",
    "yearly": "Hosted, yearly",
}

# What a card in the subscriptions and in the invoices of Billing is.
SUBSCRIPTION_CARDS: Final[str] = '#billing-subscriptions-section [id^="subscription-"]'
INVOICE_CARDS: Final[str] = '#billing-invoices-section [id^="invoice-"]'


def open_billing(page: Page, buyer: HostedBuyer) -> None:
    """Log in, and go to Billing."""
    log_in(page, buyer.user.email, buyer.user.password)
    page.goto(BILLING)
    wait_for_hydration(page)


def start_checkout(page: Page, plan: str) -> None:
    """Choose a plan on Billing, which takes the browser to Stripe."""
    page.locator(PLAN_BUTTONS[plan]).click()
    wait_for_checkout(page)


def buy(page: Page, buyer: HostedBuyer, plan: str = "monthly") -> None:
    """Log in, subscribe on Checkout with a card that works, and come back licensed.

    The way back is what is waited for, and then the subscription that the
    webhook brings, so that what a test does next has something to act on.
    """
    open_billing(page, buyer)
    start_checkout(page, plan)
    pay_on_checkout(page, email=buyer.user.email)
    wait_for_return_to(page, "checkout=success")
    expect_subscription(page, PLAN_NAMES[plan])
    expect_invoices(page, 1)
    # The state is read when the page loads, and the license follows the paid
    # invoice a moment after the invoice is listed, so it is looked at again.
    expect_billing_state(page, "Licensed")


def expect_subscription(page: Page, text: str | re.Pattern[str]) -> None:
    """Wait until the subscription card of Billing says something."""
    reload_until(
        page,
        lambda: expect(page.locator(SUBSCRIPTION_CARDS).first).to_contain_text(
            text, timeout=2_000
        ),
    )


def expect_invoices(page: Page, count: int) -> None:
    """Wait until Billing lists that many invoices, which is what was licensed."""
    reload_until(
        page,
        lambda: expect(page.locator(INVOICE_CARDS)).to_have_count(count, timeout=2_000),
    )


def subscription_text(page: Page) -> str:
    """What the subscription card says, with its dates."""
    return page.locator(SUBSCRIPTION_CARDS).first.inner_text()
