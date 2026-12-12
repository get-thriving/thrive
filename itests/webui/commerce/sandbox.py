"""The Stripe sandbox, driven from the tests.

What the buyer does is done on Stripe's pages. What Stripe does on its own, a
month going by or a card that stops working, can't be done there, so the tests
ask the sandbox for it through its API: a test clock moves the time of a
customer forward, a card that is declined when charged takes the place of the
good one, a charge is refunded. What the instance does about it is then looked
at on Billing, as the buyer sees it.

It only takes a key of a sandbox (`sk_test_...`), from the same
`secrets/stripe/<sandbox>.env` the instance was started with.
"""

import os
import time
from pathlib import Path
from typing import Final

import stripe

_REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[3]
# How long Stripe may take to move a clock, and to send what happened to it.
_CLOCK_TIMEOUT_SECONDS: Final[int] = 240
# A subscription renews at the end of its period, and the invoice it makes is
# finalized and paid about an hour later, as the clock goes by.
_AFTER_RENEWAL_SECONDS: Final[int] = 3 * 60 * 60


def sandbox_name() -> str:
    """The sandbox the instance sells through.

    `mise test:int` says it (`ITEST_STRIPE_SANDBOX`): it is the one the instance was
    started with (`--stripe` of `run:srv`), or what `--stripe` of the test run says.
    Without it, `dev`.
    """
    return os.getenv("ITEST_STRIPE_SANDBOX", "dev")


def _read_api_key(sandbox: str) -> str:
    path = _REPO_ROOT / "secrets" / "stripe" / f"{sandbox}.env"
    if not path.exists():
        raise RuntimeError(f"The {sandbox} sandbox has no keys in {path}")
    for line in path.read_text().splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "STRIPE_API_KEY":
            key = value.strip().strip('"').strip("'")
            if not key.startswith(("sk_test_", "rk_test_")):
                raise RuntimeError(
                    f"{path} has a key that is not of a sandbox: the tests move "
                    "time and money, and only do it in one"
                )
            return key
    raise RuntimeError(f"{path} has no STRIPE_API_KEY")


class StripeSandbox:
    """What the tests do to the Stripe sandbox, on the side of Stripe."""

    def __init__(self, sandbox: str) -> None:
        """Constructor."""
        # On the API version the SDK was generated for, which is the one that the
        # instance's client is pinned to (`StripeClient.API_VERSION`).
        self._client = stripe.StripeClient(_read_api_key(sandbox))

    # Time

    def new_test_clock(self) -> str:
        """A clock that stands still, at this moment, until it is moved."""
        clock = self._client.v1.test_helpers.test_clocks.create(
            params={"frozen_time": int(time.time()), "name": "itest"}
        )
        return str(clock.id)

    def delete_test_clock(self, clock_id: str) -> None:
        """Delete a clock, and with it the customers and subscriptions on it."""
        self._client.v1.test_helpers.test_clocks.delete(clock_id)

    def advance_past_renewal(self, clock_id: str, customer_id: str) -> None:
        """Move the clock to just after the customer's subscription renews."""
        subscription = self._subscription_of(customer_id)
        item = subscription["items"]["data"][0]
        self._advance_to(
            clock_id, int(item["current_period_end"]) + _AFTER_RENEWAL_SECONDS
        )

    def advance_days(self, clock_id: str, days: int) -> None:
        """Move the clock forward."""
        frozen = self._client.v1.test_helpers.test_clocks.retrieve(clock_id)
        self._advance_to(clock_id, int(frozen.frozen_time) + days * 24 * 60 * 60)

    def _advance_to(self, clock_id: str, frozen_time: int) -> None:
        clocks = self._client.v1.test_helpers.test_clocks
        clocks.advance(clock_id, params={"frozen_time": frozen_time})
        deadline = time.monotonic() + _CLOCK_TIMEOUT_SECONDS
        while clocks.retrieve(clock_id).status != "ready":
            if time.monotonic() > deadline:
                raise AssertionError(f"Clock {clock_id} did not get to {frozen_time}")
            time.sleep(2)

    # The customer's subscription and cards

    def _subscription_of(self, customer_id: str) -> stripe.Subscription:
        page = self._client.v1.subscriptions.list(
            params={"customer": customer_id, "status": "all", "limit": 10}
        )
        if len(page.data) == 0:
            raise AssertionError(f"{customer_id} has no subscription")
        return page.data[0]

    def pay_open_invoices(self, customer_id: str) -> None:
        """Pay what is owed with the card that is the default now."""
        page = self._client.v1.invoices.list(
            params={"customer": customer_id, "status": "open"}
        )
        for invoice in page.data:
            self._client.v1.invoices.pay(invoice.id)

    # Customers that no user owns, as the store makes them: Checkout makes one
    # for the email it collects, and there is no account to close afterwards.

    def customer_with_email(self, email: str) -> str:
        """The customer Checkout made for an email address."""
        page = self._client.v1.customers.list(params={"email": email, "limit": 10})
        if len(page.data) != 1:
            raise AssertionError(
                f"Expected one customer with {email} and found {len(page.data)}"
            )
        return str(page.data[0].id)

    def delete_customers_with_email(self, email: str) -> None:
        """Delete what a purchase made, which ends its subscriptions as well."""
        page = self._client.v1.customers.list(params={"email": email, "limit": 10})
        for customer in page.data:
            self._client.v1.customers.delete(customer.id)

    # What happens to the subscription outside our pages

    def cancel_at_period_end(self, customer_id: str) -> None:
        """What a cancellation from the Stripe dashboard does."""
        self._client.v1.subscriptions.update(
            self._subscription_of(customer_id).id,
            params={"cancel_at_period_end": True},
        )

    def cancel_now(self, customer_id: str) -> None:
        """End the subscription at once, as the dashboard can."""
        self._client.v1.subscriptions.cancel(self._subscription_of(customer_id).id)

    def refund_latest_charge(self, customer_id: str) -> None:
        """Give back the whole of what the customer paid last."""
        page = self._client.v1.charges.list(
            params={"customer": customer_id, "limit": 1}
        )
        if len(page.data) == 0:
            raise AssertionError(f"{customer_id} was never charged")
        self._client.v1.refunds.create(params={"charge": page.data[0].id})
