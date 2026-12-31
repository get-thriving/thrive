"""Tests for the page a self-hosted buyer comes back to after paying."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.commerce.sub.customer.self_hosted_checkout_state import (
    SelfHostedCheckoutState,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_snapshot import (
    StripeCheckoutSessionSnapshot,
)
from jupiter.core.commerce.sub.customer.use_case.load_self_hosted_checkout_result import (
    LoadSelfHostedCheckoutResultArgs,
    LoadSelfHostedCheckoutResultUseCase,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    CommerceWorld,
    context_at,
    days,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import (
    SELF_HOSTED_SUBSCRIPTION_ID,
    guest_mutation_use_case,
    renewal,
    self_hosted_purchase,
)
from jupiter.core.commerce.testing.stripe_events import ORIGIN, OTHER_ORIGIN
from jupiter.framework.errors import InputValidationError

SESSION_ID = StripeCheckoutSessionId("cs_test_SelfHosted")


def _session(**changes: Any) -> StripeCheckoutSessionSnapshot:
    """A Checkout session this deployment made for the self-hosted license, paid."""
    fields: dict[str, Any] = {
        "session_id": SESSION_ID,
        "is_paid": True,
        "subscription_id": SELF_HOSTED_SUBSCRIPTION_ID,
        "price_lookup_key": PriceLookupKey.SELFHOSTED_YEARLY,
        "origin": ORIGIN,
    }
    return StripeCheckoutSessionSnapshot(**{**fields, **changes})


async def _checkout_result(w: CommerceWorld) -> Any:
    use_case = guest_mutation_use_case(LoadSelfHostedCheckoutResultUseCase, w)
    return await use_case._execute(
        cast(Any, SimpleNamespace()),
        LoadSelfHostedCheckoutResultArgs(checkout_session_id=SESSION_ID),
    )


def test_a_paid_self_hosted_purchase_hands_over_the_license_file() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.READY
        assert result.license_file.file_name == (
            f"thrive-{days(365).as_date()}.thrive-license"
        )
        assert result.license_file.text == issued.token
        assert str(result.license_file.licensee_name) == "The Smiths"
        assert result.license_file.ends_at == days(365)

    run_in_commerce_world(scenario)


def test_the_license_file_is_the_latest_one_after_a_renewal() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        w.stripe.invoices.append(renewal())
        issued = await w.reconcile(subscription)
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.license_file.text == max(issued, key=lambda i: i.ends_at).token

    run_in_commerce_world(scenario)


def test_a_purchase_whose_license_is_not_issued_yet_is_waiting() -> None:
    async def scenario(w: CommerceWorld) -> None:
        await self_hosted_purchase(w)
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING
        assert result.license_file is None

    run_in_commerce_world(scenario)


def test_a_purchase_the_mirror_has_not_heard_of_yet_is_waiting() -> None:
    async def scenario(w: CommerceWorld) -> None:
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING

    run_in_commerce_world(scenario)


def test_a_session_that_made_no_subscription_yet_is_waiting() -> None:
    async def scenario(w: CommerceWorld) -> None:
        w.stripe.sessions[SESSION_ID] = _session(subscription_id=None)

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING

    run_in_commerce_world(scenario)


def test_a_purchase_that_was_not_paid_has_no_file() -> None:
    async def scenario(w: CommerceWorld) -> None:
        w.stripe.sessions[SESSION_ID] = _session(is_paid=False)

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.NOT_PAID
        assert result.license_file is None

    run_in_commerce_world(scenario)


def test_a_refunded_purchase_has_no_file() -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.REFUNDED
        assert result.license_file is None

    run_in_commerce_world(scenario)


@pytest.mark.parametrize(
    "session",
    [
        None,
        _session(origin=OTHER_ORIGIN),
        _session(origin=None),
        _session(price_lookup_key=PriceLookupKey.HOSTED_MONTHLY),
        _session(price_lookup_key=None),
    ],
    ids=[
        "unknown",
        "another deployment's",
        "not stamped",
        "a hosted price",
        "not in the catalog",
    ],
)
def test_a_session_that_is_not_ours_to_hand_a_license_for_is_not_found(
    session: StripeCheckoutSessionSnapshot | None,
) -> None:
    async def scenario(w: CommerceWorld) -> None:
        subscription = await self_hosted_purchase(w)
        await w.reconcile(subscription)
        if session is not None:
            w.stripe.sessions[SESSION_ID] = session

        with pytest.raises(InputValidationError, match="can't be found"):
            await _checkout_result(w)

    run_in_commerce_world(scenario)
