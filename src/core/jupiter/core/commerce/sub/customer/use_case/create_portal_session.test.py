"""Tests for a user opening the portal where they manage what they pay for."""

from typing import Any

import pytest
from jupiter.core.commerce.sub.customer.use_case.create_portal_session import (
    CreatePortalSessionArgs,
    CreatePortalSessionUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import commerce_ports, logged_in_at_now
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.users.root import User
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _portal(w: CommerceWorld, user: User) -> Any:
    use_case = object.__new__(CreatePortalSessionUseCase)
    use_case._ports = commerce_ports(w)  # type: ignore[misc]
    return await use_case._perform_mutation(
        NoOpProgressReporter(),
        logged_in_at_now(user),
        CreatePortalSessionArgs(
            return_url=SystemUrl("https://app.example.com/account")
        ),
    )


def test_the_portal_opens_for_a_customer() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user)

        result = await _portal(w, user)

        assert str(result.url) == "https://billing.stripe.test/session"
        assert w.stripe.portals == [
            (customer.stripe_customer_id, "https://app.example.com/account")
        ]

    run_in_commerce_world(scenario)


def test_the_portal_has_nothing_to_show_someone_who_never_bought() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        with pytest.raises(InputValidationError, match="no subscription"):
            await _portal(w, user)

        assert w.stripe.portals == []

    run_in_commerce_world(scenario)
