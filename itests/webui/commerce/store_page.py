"""The self-hosted store, as someone with no account uses it.

The store lives on the hosted instance, in the pages that need no sign-in: a form
that asks who the license is for, Stripe's Checkout that asks for the email and
the card, and the page Stripe sends the buyer back to, which gives the license
file. A buyer is told nothing about whether an address ever bought, so what is
checked of "email me my license" is what the instance sent.
"""

import base64
import json
import re
from dataclasses import dataclass
from typing import Final
from urllib.parse import unquote

from playwright.sync_api import Page, expect

from itests.helpers import fill_after_hydration, wait_for_hydration
from itests.webui.commerce.stripe_pages import (
    CARD_THAT_WORKS,
    pay_on_checkout,
    wait_for_checkout,
    wait_for_return_to,
)

STORE: Final[str] = "/app/public/store/self-hosted"
STORE_LICENSE: Final[str] = f"{STORE}/license"
STORE_MANAGE: Final[str] = f"{STORE}/manage"
SUCCESS_URL_PART: Final[str] = f"{STORE}/success"

# What the license is for, as the buyer types it into the store.
LICENSEE: Final[str] = "Itest Organization"
# How long the success page may take to have the license: it polls for the
# webhook, and gives up after a minute.
READY_TIMEOUT_MS: Final[int] = 70_000

_DATA_URL_PREFIX: Final[str] = "data:text/plain;charset=utf-8,"


def open_store(page: Page) -> None:
    """Go to the store, which asks for no sign-in."""
    page.goto(STORE)
    wait_for_hydration(page)


def start_purchase(page: Page, licensee: str = LICENSEE) -> None:
    """Say who the license is for, and go to Checkout."""
    open_store(page)
    fill_after_hydration(page.locator('input[name="licenseeName"]'), licensee)
    page.get_by_role("button", name="Buy a license").click()
    wait_for_checkout(page)


def buy_a_license(
    page: Page, email: str, licensee: str = LICENSEE, *, card: str = CARD_THAT_WORKS
) -> None:
    """Buy through the store, and land on the success page."""
    start_purchase(page, licensee)
    pay_on_checkout(page, email=email, card=card)
    wait_for_return_to(page, SUCCESS_URL_PART)


def expect_the_license_to_be_given(page: Page) -> None:
    """Wait for the success page to have the file, which comes with the webhook."""
    expect(page.locator("#store-ready")).to_be_visible(timeout=READY_TIMEOUT_MS)


def license_on_the_page(page: Page) -> tuple[str, str]:
    """The name and the text of the file the success page gives for download.

    The link is a data URL with the file in it, so what a browser would save is
    read from the link.
    """
    link = page.locator("#store-download")
    href = link.get_attribute("href")
    file_name = link.get_attribute("download")
    assert href is not None
    assert href.startswith(_DATA_URL_PREFIX), href
    assert file_name is not None
    return file_name, unquote(href[len(_DATA_URL_PREFIX) :])


@dataclass(frozen=True)
class LicenseClaimsRead:
    """What a license says of what was bought."""

    channel: str
    seats: int
    grace_days: int
    starts_at: int
    ends_at: int
    licensee_name: str | None
    licensee_email: str | None


def claims_of(license_text: str) -> LicenseClaimsRead:
    """What a license says, read from its token without checking the signature.

    The signature is the instance's to check when the file is uploaded, and the
    tests have no key. What is looked at is what the buyer was promised.
    """
    parts = license_text.split(".")
    assert len(parts) == 3, "A license is a signed token of three parts"
    padded = parts[1] + "=" * (-len(parts[1]) % 4)
    claims = json.loads(base64.urlsafe_b64decode(padded))
    licensee = claims.get("licensee", {})
    return LicenseClaimsRead(
        channel=str(claims["channel"]),
        seats=int(claims["seats"]),
        grace_days=int(claims["grace_days"]),
        starts_at=int(claims["starts_at"]),
        ends_at=int(claims["ends_at"]),
        licensee_name=licensee.get("name"),
        licensee_email=licensee.get("email"),
    )


def ask_for_the_license(page: Page, email: str) -> None:
    """Fill in "Email me my license" and send it, which always answers the same."""
    page.goto(STORE_LICENSE)
    wait_for_hydration(page)
    fill_after_hydration(page.locator('input[name="emailAddress"]'), email)
    page.get_by_role("button", name="Email it to me").click()
    page.wait_for_url(re.compile(r".*/license\?asked=1$"))
    expect(page.locator("#store-license-asked")).to_be_visible()
