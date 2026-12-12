"""Someone with no account buys a license for a self-hosted Thrive, in the store.

The store is a page of the hosted instance that needs no sign-in. The buyer says
who the license is for, pays on Stripe's Checkout, which asks for the email and
the card, and is sent back to a page that gives them the file, once the webhook
has made the license. What is checked is what the buyer sees, and what is in the
file they are given. Nobody owns what is bought, so the Stripe customer is
deleted after each test (`store_buyer_email`).
"""

import re
from datetime import timedelta

from playwright.sync_api import Page, expect

from itests.helpers import wait_for_hydration
from itests.webui.commerce.conftest import Mailbox
from itests.webui.commerce.sandbox import StripeSandbox
from itests.webui.commerce.store_page import (
    LICENSEE,
    STORE,
    STORE_MANAGE,
    SUCCESS_URL_PART,
    buy_a_license,
    claims_of,
    expect_the_license_to_be_given,
    license_on_the_page,
    open_store,
    start_purchase,
)
from itests.webui.commerce.stripe_pages import (
    CARD_THAT_IS_DECLINED,
    STRIPE_TIMEOUT_MS,
    pay_on_checkout,
    reload_until,
)


def test_webui_commerce_the_store_needs_no_sign_in(page: Page) -> None:
    """Anyone can open the store, and the page for those who lost their license."""
    open_store(page)

    expect(page.locator("#store-what-you-get")).to_be_visible()
    expect(page.locator('input[name="licenseeName"]')).to_be_visible()
    expect(page.get_by_role("button", name="Buy a license")).to_be_visible()

    page.get_by_role("link", name="I already bought one").click()

    expect(page.locator("#store-license-explain")).to_be_visible()
    expect(page.locator('input[name="emailAddress"]')).to_be_visible()


def test_webui_commerce_the_store_wants_to_know_who_the_license_is_for(
    page: Page,
) -> None:
    """With no name it doesn't go to Checkout: the name is asked on our page."""
    open_store(page)

    page.get_by_role("button", name="Buy a license").click()

    expect(page.locator("body")).to_contain_text("cannot be empty")
    assert "checkout.stripe.com" not in page.url
    assert page.url.endswith(STORE)


def test_webui_commerce_a_license_bought_in_the_store_is_given_on_the_page_after_paying(
    page: Page, store_buyer_email: str
) -> None:
    """Pay on Checkout, and the page Stripe sends the buyer back to has the file."""
    buy_a_license(page, store_buyer_email)

    expect_the_license_to_be_given(page)
    expect(page.locator("#store-ready")).to_contain_text(LICENSEE)

    file_name, text = license_on_the_page(page)
    assert re.fullmatch(
        r"thrive-\d{4}-\d{2}-\d{2}\.thrive-license", file_name
    ), file_name
    # What the buyer was promised: five seats for a year, to whoever they said,
    # at the email they gave Stripe, with the grace of a self-hosted license.
    claims = claims_of(text)
    assert claims.channel == "self-hosted"
    assert claims.seats == 5
    assert claims.grace_days == 30
    assert claims.licensee_name == LICENSEE
    assert claims.licensee_email == store_buyer_email
    lasts = timedelta(seconds=claims.ends_at - claims.starts_at)
    assert timedelta(days=360) <= lasts <= timedelta(days=370), lasts


def test_webui_commerce_the_success_page_needs_the_link_stripe_sent(page: Page) -> None:
    """Opened by hand, with no session or one that isn't ours, it gives nothing."""
    for query in ("", "?session_id=cs_test_made_up_by_hand"):
        page.goto(f"{SUCCESS_URL_PART}{query}")
        wait_for_hydration(page)

        expect(page.locator("#store-not-found")).to_be_visible()
        expect(page.locator("#store-download")).to_have_count(0)


def test_webui_commerce_a_card_that_is_declined_buys_no_license(
    page: Page, store_buyer_email: str, mailbox: Mailbox
) -> None:
    """Checkout says so, the buyer stays on it, and nothing is sent."""
    start_purchase(page)

    pay_on_checkout(page, card=CARD_THAT_IS_DECLINED, email=store_buyer_email)

    expect(page.locator("body")).to_contain_text(
        re.compile(r"declined", re.IGNORECASE), timeout=STRIPE_TIMEOUT_MS
    )
    assert "checkout.stripe.com" in page.url
    assert mailbox.sent_to(store_buyer_email) == []


def test_webui_commerce_a_refunded_purchase_takes_the_license_back(
    page: Page, store_buyer_email: str, stripe_sandbox: StripeSandbox
) -> None:
    """The page that gave the file says, once Stripe has refunded, that it is gone."""
    buy_a_license(page, store_buyer_email)
    expect_the_license_to_be_given(page)

    stripe_sandbox.refund_latest_charge(
        stripe_sandbox.customer_with_email(store_buyer_email)
    )

    reload_until(
        page,
        lambda: expect(page.locator("#store-refunded")).to_be_visible(timeout=2_000),
    )
    expect(page.locator("#store-download")).to_have_count(0)


def test_webui_commerce_managing_the_subscription_goes_to_stripes_login(
    page: Page,
) -> None:
    """The store has no accounts: a buyer manages the subscription on Stripe's login."""
    page.goto(STORE_MANAGE)

    page.wait_for_url(
        re.compile(r"^https://billing\.stripe\.com/.*"), timeout=STRIPE_TIMEOUT_MS
    )
