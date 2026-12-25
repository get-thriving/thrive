"""Tests for the deployment something in Stripe belongs to."""

from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.testing.stripe_events import ORIGIN, OTHER_ORIGIN
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.core.universe import Universe


def test_an_origin_is_stored_and_read_back() -> None:
    """Its instance, environment and universe."""
    assert stored_and_read_back(ORIGIN) == ORIGIN


def test_origins_differ_by_any_of_their_parts() -> None:
    """Two instances sharing a sandbox tell their things apart."""
    assert ORIGIN != OTHER_ORIGIN
    assert ORIGIN == StripeOrigin(
        instance=Instance("main"), env=Env.LOCAL, universe=Universe("dev")
    )
    assert ORIGIN != StripeOrigin(
        instance=Instance("main"), env=Env.STAGING, universe=Universe("dev")
    )
