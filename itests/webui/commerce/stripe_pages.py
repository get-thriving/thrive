"""Driving Stripe's own pages, which are not ours and have no ids of ours.

Checkout and the portal are pages of Stripe's, in its sandbox. What they look
like is Stripe's to change, so what is looked for is kept here, in one place,
and found in more than one way where Stripe has more than one. When a step
can't find what it expects, a picture of the page is saved to
`.build-cache/itest/stripe/`, which is the quickest way to see what changed.
"""

import re
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Final
from urllib.parse import urljoin

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page, Request, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from itests.helpers import wait_for_hydration

# Stripe's pages are slow to come up, and the money moves on its side.
STRIPE_TIMEOUT_MS: Final[int] = 60_000
# How long a webhook may take to get from Stripe to the instance and be acted on.
WEBHOOK_TIMEOUT_SECONDS: Final[int] = 90

# Cards Stripe's sandbox takes (https://docs.stripe.com/testing).
CARD_THAT_WORKS: Final[str] = "4242424242424242"
CARD_THAT_IS_DECLINED: Final[str] = "4000000000000002"
# Attaches fine, and is declined whenever it is charged: for a renewal that fails.
CARD_THAT_FAILS_WHEN_CHARGED: Final[str] = "4000000000000341"

_PICTURES: Final[Path] = Path(".build-cache/itest/stripe")

BILLING: Final[str] = "/app/workspace/billing"


@contextmanager
def _picture_when_it_fails(page: Page, name: str) -> Iterator[None]:
    """Save a picture of the page if what is inside doesn't work out."""
    try:
        yield
    except Exception:
        _PICTURES.mkdir(parents=True, exist_ok=True)
        path = _PICTURES / f"{name}-{int(time.time())}.png"
        try:
            page.screenshot(path=str(path), full_page=True)
        except PlaywrightError:  # nosec B110
            pass
        raise


def wait_for_checkout(page: Page) -> None:
    """Wait until the browser is on Stripe's Checkout."""
    with _picture_when_it_fails(page, "waiting-for-checkout"):
        page.wait_for_url(
            re.compile(r"^https://checkout\.stripe\.com/.*"), timeout=STRIPE_TIMEOUT_MS
        )
        # The card's own fields may be folded away until the card is chosen, so
        # what says that Checkout is up is the button that pays, which is always
        # there.
        page.get_by_test_id("hosted-payment-submit-button").wait_for(
            state="visible", timeout=STRIPE_TIMEOUT_MS
        )


def _card_number(page: Page) -> Locator:
    return (
        page.locator("#cardNumber")
        .or_(page.get_by_label(re.compile(r"card number", re.IGNORECASE)))
        .first
    )


def _choose_card(page: Page) -> None:
    """Pick the card among the payment methods, which fold its fields away.

    The list is greyed out while Checkout is still loading, and it draws itself
    again when the email it was given has been looked up (for Link), which undoes
    a choice made too early. So the card is chosen until its fields are there.
    The button of the item is only a hidden overlay, so it is the item that is
    clicked.
    """
    deadline = time.monotonic() + STRIPE_TIMEOUT_MS / 1000
    while not _card_number(page).is_visible():
        if time.monotonic() > deadline:
            _card_number(page).wait_for(state="visible", timeout=1_000)
        try:
            page.get_by_test_id("card-accordion-item").first.click(timeout=3_000)
            _card_number(page).wait_for(state="visible", timeout=2_500)
        except PlaywrightTimeoutError:
            page.wait_for_timeout(500)


def _optional(locator: Locator) -> Locator | None:
    """The field, if the page has one: not every Checkout asks for everything."""
    return locator if locator.count() > 0 else None


def pay_on_checkout(
    page: Page,
    *,
    card: str = CARD_THAT_WORKS,
    email: str | None = None,
    name: str = "Itest Buyer",
    postal_code: str = "12345",
) -> None:
    """Fill Stripe's Checkout with a test card, and pay.

    The email is only filled when Checkout asks for it, which it doesn't for a
    customer we already made, whose email is its own.
    """
    with _picture_when_it_fails(page, "paying-on-checkout"):
        _choose_card(page)

        if email is not None:
            email_field = _optional(page.locator("#email"))
            if email_field is not None and email_field.is_editable():
                email_field.fill(email)

        _card_number(page).fill(card)
        page.locator("#cardExpiry").or_(
            page.get_by_label(re.compile(r"expir", re.IGNORECASE))
        ).first.fill("12 / 34")
        page.locator("#cardCvc").or_(
            page.get_by_label(re.compile(r"cvc|security code", re.IGNORECASE))
        ).first.fill("123")

        # What else Checkout asks for (a postal code, for some countries) shows up
        # once the card is in.
        page.wait_for_timeout(1_000)
        name_field = _optional(
            page.locator("#billingName").or_(
                page.get_by_label(re.compile(r"name on card|cardholder", re.IGNORECASE))
            )
        )
        if name_field is not None:
            name_field.first.fill(name)
        postal_field = _optional(
            page.locator("#billingPostalCode").or_(
                page.get_by_label(re.compile(r"zip|postal", re.IGNORECASE))
            )
        )
        if postal_field is not None:
            postal_field.first.fill(postal_code)

        _submit(page)


def _submit(page: Page) -> None:
    """Click "Pay and subscribe", and make sure Checkout took the click.

    Checkout recalculates the tax when the fields change, and a click that lands
    in the middle of that is dropped without a word. So the page settles first,
    and what says that the payment was taken is the request that confirms it,
    which is waited for: no request, and the click is made again, another way.

    The click does not wait for the navigations it starts: Stripe sends the
    browser back through a few redirects, a click gives up on a chain this long
    though the money moved, and `wait_for_return_to` is what waits for the way
    back. The button is found by its id only: a button whose name starts with
    "pay" is also the folded card's overlay ("Pay with card"), which comes first
    on the page and can't be clicked.
    """
    seen: list[str] = []

    def note(request: Request) -> None:
        if "stripe.com" in request.url:
            seen.append(f"{request.method} {request.url.split('?')[0]}")

    page.on("request", note)
    try:
        # Out of the last field, so that it is validated, and let the tax settle.
        page.keyboard.press("Tab")
        page.wait_for_timeout(2_000)
        button = page.get_by_test_id("hosted-payment-submit-button")
        button.wait_for(state="visible", timeout=STRIPE_TIMEOUT_MS)
        for attempt in range(3):
            try:
                with page.expect_request(
                    lambda request: request.method == "POST"
                    and "/confirm" in request.url,
                    timeout=10_000,
                ):
                    if attempt == 0:
                        button.click(no_wait_after=True)
                    elif attempt == 1:
                        # What a person does with the keyboard.
                        button.focus()
                        page.keyboard.press("Enter")
                    else:
                        button.click(force=True, no_wait_after=True)
                return
            except PlaywrightTimeoutError:
                page.wait_for_timeout(1_000)
        _PICTURES.mkdir(parents=True, exist_ok=True)
        stamp = int(time.time())
        (_PICTURES / f"after-pay-click-{stamp}.txt").write_text("\n".join(seen))
        with _picture_when_it_fails(page, "no-confirm-after-pay"):
            raise AssertionError(
                "Checkout took no payment after three clicks. What the page asked "
                f"of Stripe is in {_PICTURES}/after-pay-click-{stamp}.txt"
            )
    finally:
        page.remove_listener("request", note)


def wait_for_return_to(page: Page, url_part: str) -> None:
    """Wait until Stripe has sent the browser back to the instance."""
    with _picture_when_it_fails(page, "waiting-for-return"):
        page.wait_for_url(
            lambda url: "stripe.com" not in url and url_part in url,
            timeout=STRIPE_TIMEOUT_MS,
        )
        wait_for_hydration(page)


def reload_until(
    page: Page,
    check: Callable[[], None],
    *,
    timeout_seconds: int = WEBHOOK_TIMEOUT_SECONDS,
) -> None:
    """Reload the page until a check passes: what Stripe tells us comes by webhook.

    The browser is back on the instance before the instance has heard from
    Stripe, so what is bought shows up a moment later.
    """
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            check()
            return
        except AssertionError:
            if time.monotonic() > deadline:
                with _picture_when_it_fails(page, "waiting-for-webhook"):
                    raise
            page.wait_for_timeout(3_000)
            page.reload()
            with _picture_when_it_fails(page, "waiting-for-reload"):
                try:
                    wait_for_hydration(page)
                except PlaywrightError as error:
                    raise AssertionError(
                        f"The page did not come up after a reload, on {page.url}"
                    ) from error


def expect_billing_state(page: Page, text: str) -> None:
    """Wait until Billing says where the user stands."""
    reload_until(
        page,
        lambda: expect(page.locator("#billing-state")).to_contain_text(
            text, timeout=2_000
        ),
    )


# The portal. Its pages are found by what they say: the names of its links and
# buttons, which is how a person finds them. Stripe has changed its looks (in
# December 2026): it opens on an Overview of the plans, with Wallet and History
# beside it, and each plan has a page of its own, where it is updated, canceled
# and given another card.


def open_portal(page: Page) -> None:
    """Go from Billing to the customer portal, and wait until it is up."""
    page.locator("#billing-manage").click()
    page.wait_for_url(
        re.compile(r"^https://billing\.stripe\.com/.*"), timeout=STRIPE_TIMEOUT_MS
    )
    wait_for_portal_home(page)


def wait_for_portal_home(page: Page) -> None:
    """Wait until the portal shows the plans, which is its front page."""
    with _picture_when_it_fails(page, "waiting-for-portal"):
        page.get_by_role("heading", name="Active plans").wait_for(
            state="visible", timeout=STRIPE_TIMEOUT_MS
        )


def _portal_menu(page: Page, link_to: str) -> None:
    """Follow a link of the menu, which is found by where it goes."""
    page.locator(f'a[href^="{link_to}"]').first.click()


def portal_open_overview(page: Page) -> None:
    """Go to the front page of the portal."""
    _portal_menu(page, "/p/session?")
    wait_for_portal_home(page)


def portal_open_wallet(page: Page) -> None:
    """Go to the page with the cards, and who the customer is."""
    _portal_menu(page, "/p/session/wallet")
    page.get_by_role("heading", name="Payment methods").wait_for(
        state="visible", timeout=STRIPE_TIMEOUT_MS
    )


def portal_open_history(page: Page) -> None:
    """Go to the page with the invoices.

    The page is loaded by its address. Reached by the menu, which changes the page
    without loading one, it was seen (on the ci sandbox) to stay on "No history
    yet" and never list the invoices, which a load does.
    """
    href = page.locator('a[href^="/p/session/invoices"]').first.get_attribute("href")
    assert href is not None
    page.goto(urljoin(page.url, href))
    page.get_by_role("list", name="Invoice history").wait_for(
        state="visible", timeout=STRIPE_TIMEOUT_MS
    )


def portal_open_plan(page: Page) -> None:
    """Go from the front page to the page of the (only) plan."""
    page.get_by_role("region", name="Active plans").get_by_role("link").first.click()
    # What every plan page has is its "Payment method". Its "Update plan" and
    # "Cancel plan" are not links all the time: they are greyed out when the
    # plan is overdue.
    page.get_by_text("Payment method", exact=True).first.wait_for(
        state="visible", timeout=STRIPE_TIMEOUT_MS
    )


def portal_cancel_subscription(page: Page) -> None:
    """Cancel the plan in the portal, which ends it with its period."""
    with _picture_when_it_fails(page, "portal-cancel"):
        portal_open_plan(page)
        page.get_by_role("link", name="Cancel plan", exact=True).click()
        page.get_by_role(
            "button", name=re.compile(r"^cancel plan", re.IGNORECASE)
        ).click()
        page.get_by_role("heading", name="Plan canceled").wait_for(
            state="visible", timeout=STRIPE_TIMEOUT_MS
        )
        page.get_by_role("button", name="Return to Overview").click()
        wait_for_portal_home(page)


def portal_keep_subscription(page: Page) -> None:
    """Change one's mind in the portal, after canceling: it renews again."""
    with _picture_when_it_fails(page, "portal-keep"):
        portal_open_plan(page)
        page.get_by_role("link", name="Reactivate plan", exact=True).click()
        page.get_by_role(
            "button", name=re.compile(r"^reactivate plan", re.IGNORECASE)
        ).click()
        wait_for_portal_home(page)


def portal_switch_plan(page: Page, interval: str) -> None:
    """Change to the monthly or the annual plan in the portal, and pay what it asks.

    `interval` is the name the portal gives it: "Monthly" or "Annual".
    """
    with _picture_when_it_fails(page, "portal-switch-plan"):
        portal_open_plan(page)
        page.get_by_role("link", name="Update plan", exact=True).click()
        # The radio is laid over its label, and takes the click aimed at the
        # label, so the click is forced.
        page.locator("label", has_text=interval).first.click(force=True)
        # The button is named "Select plan" on one account and "Select plan
        # Thrive" (with the product) on another.
        page.get_by_role(
            "button", name=re.compile(r"^select plan", re.IGNORECASE)
        ).click()
        page.get_by_text("Confirm your update").wait_for(
            state="visible", timeout=STRIPE_TIMEOUT_MS
        )
        page.get_by_role(
            "button",
            name=re.compile(r"^(subscribe and pay|confirm|update)", re.IGNORECASE),
        ).first.click()
        # It ends on the page of the plan, not on the front page.
        page.wait_for_url(
            lambda url: "billing.stripe.com" in url
            and "/update" not in url
            and "/confirm" not in url,
            timeout=STRIPE_TIMEOUT_MS,
        )
        portal_open_overview(page)


def portal_change_card(page: Page, card: str, *, expiry: str = "12 / 34") -> None:
    """Give the plan another card, which is paid with from now on.

    This is what a customer does, and the only way for a subscription that Checkout
    made with Managed Payments, whose card the API doesn't let be changed. The
    card's fields are Stripe's, in a frame of their own. The form looks the email
    up for Link and draws itself again when that is done, which empties what was
    typed, so the fields are filled until they hold what was typed.
    """
    step = ["opening the plan"]
    with _picture_when_it_fails(page, "portal-add-card"):
        try:
            _change_card(page, card, expiry, step)
        except Exception as error:
            raise AssertionError(
                f"Changing the card failed at {step[0]} (on {page.url}): {error}"
            ) from error


def _change_card(page: Page, card: str, expiry: str, step: list[str]) -> None:
    portal_open_plan(page)
    step[0] = "opening the card form"
    # A plan in good standing says "Change payment method", and one that is
    # overdue says "Update payment method", for the same thing.
    page.get_by_role(
        "link", name=re.compile(r"^(change|update) payment method$", re.IGNORECASE)
    ).or_(
        page.get_by_role(
            "button",
            name=re.compile(r"^(change|update) payment method$", re.IGNORECASE),
        )
    ).first.click()
    frame = page.frame_locator('iframe[title="Secure payment input frame"]')
    add_link = page.get_by_role("link", name="Add payment method", exact=True)
    # The cards come first, and the form after "Add payment method", unless
    # the portal has no card to list and goes straight to the form.
    add_link.or_(
        page.locator('iframe[title="Secure payment input frame"]')
    ).first.wait_for(state="visible", timeout=STRIPE_TIMEOUT_MS)
    if add_link.is_visible():
        add_link.click()
    step[0] = "filling the card in"
    number = (
        frame.locator('[name="number"]')
        .or_(frame.get_by_placeholder("1234 1234 1234 1234"))
        .first
    )
    number.wait_for(state="visible", timeout=STRIPE_TIMEOUT_MS)

    def fill_the_card() -> None:
        number.fill(card)
        frame.locator('[name="expiry"]').or_(
            frame.get_by_placeholder("MM / YY")
        ).first.fill(expiry)
        frame.locator('[name="cvc"]').or_(frame.get_by_placeholder("CVC")).first.fill(
            "123"
        )
        postal = frame.locator('[name="postalCode"]')
        if postal.count() > 0:
            postal.first.fill("12345")

    for _ in range(5):
        fill_the_card()
        page.wait_for_timeout(2_000)
        if number.input_value().replace(" ", "") == card:
            break
    else:
        raise AssertionError("The card number did not stay in its field")

    step[0] = "ticking the default and pressing Add"
    default = page.get_by_label("Use as default payment method")
    if default.count() > 0 and not default.first.is_checked():
        default.first.check()
    # The form looks the email up for Link in the background, and a click
    # while it does is let go, so Add is pressed again until the page moves on.
    # On a plan that is overdue the form pays what is owed with the new card as
    # well, and its button says so: "Pay and save".
    add = page.get_by_role(
        "button", name=re.compile(r"^(add payment method|pay and save)", re.IGNORECASE)
    )
    deadline = time.monotonic() + STRIPE_TIMEOUT_MS / 1000
    try:
        while True:
            try:
                add.click(timeout=5_000)
            except PlaywrightTimeoutError:
                # It cannot be pressed: it is disabled while the payment goes
                # through, or the page has moved on. Where the page is says which.
                pass
            try:
                page.wait_for_url(
                    lambda url: "add-payment-method" not in url, timeout=8_000
                )
                break
            except PlaywrightError:
                if time.monotonic() > deadline:
                    raise
    except PlaywrightError as error:
        # What the page says, which is more than a picture of its lower part.
        on_the_page = page.locator("body").inner_text()
        in_the_frame = frame.locator("body").first.inner_text()
        _PICTURES.mkdir(parents=True, exist_ok=True)
        page.locator('iframe[title="Secure payment input frame"]').first.screenshot(
            path=str(_PICTURES / f"portal-card-frame-{int(time.time())}.png")
        )
        raise AssertionError(
            "The portal did not take the card. "
            f"On the page: {on_the_page!r}. In the card's frame: {in_the_frame!r}"
        ) from error

    # It is back at the plan's cards, where the new one is to be picked. What
    # follows Save is a page of its own (a ".../confirmed" like the one after
    # a cancel), so it is the card list going away that says it is done.
    step[0] = "picking the new card and saving it"
    cards = page.get_by_role("heading", name="Select a payment method")
    try:
        cards.wait_for(state="visible", timeout=15_000)
    except PlaywrightError:  # The card was taken without asking which.
        pass
    if cards.is_visible():
        page.locator("label", has_text=card[-4:]).first.click()
        page.get_by_role("button", name=re.compile(r"^save", re.IGNORECASE)).click()
        try:
            cards.wait_for(state="hidden", timeout=STRIPE_TIMEOUT_MS)
        except PlaywrightError as error:
            raise AssertionError(
                "The portal did not save the card. "
                f"On the page: {page.locator('body').inner_text()!r}"
            ) from error
    step[0] = "going back to the Overview"
    portal_open_overview(page)


def return_from_portal(page: Page) -> None:
    """Follow the link back to the instance that the portal has."""
    page.get_by_role(
        "link", name=re.compile(r"^return to", re.IGNORECASE)
    ).first.click()
    wait_for_return_to(page, BILLING)
