"""Tests for where a self-hosted buyer manages their subscription."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.use_case.load_self_hosted_portal import (
    LoadSelfHostedPortalArgs,
    LoadSelfHostedPortalUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import guest_mutation_use_case
from jupiter.core.common.url import URL


def test_the_portal_login_is_the_one_stripe_was_set_up_with() -> None:
    async def scenario(w: CommerceWorld) -> None:
        use_case = guest_mutation_use_case(LoadSelfHostedPortalUseCase, w)

        result = await use_case._execute(
            cast(Any, SimpleNamespace()), LoadSelfHostedPortalArgs()
        )

        assert result.login_url == URL("https://billing.stripe.test/login")

    run_in_commerce_world(scenario)


def test_without_a_portal_login_it_is_an_error() -> None:
    async def scenario(w: CommerceWorld) -> None:
        w.stripe.portal_url = None
        use_case = guest_mutation_use_case(LoadSelfHostedPortalUseCase, w)

        with pytest.raises(StripeClient.PortalLoginNotConfiguredError):
            await use_case._execute(
                cast(Any, SimpleNamespace()), LoadSelfHostedPortalArgs()
            )

    run_in_commerce_world(scenario)
