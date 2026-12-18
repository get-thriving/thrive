"""Tests for the commerce token and how it filters use cases."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.config import (
    JupiterGlobalProperties,
    checked_commerce_backend,
    checked_license_signing_key,
)
from jupiter.core.env import Env
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.private_key import LicensePrivateKey


@pytest.mark.parametrize("hosting", list(Hosting))
@pytest.mark.parametrize("configured", [None, ""])
def test_nothing_set_is_noop(configured: str | None, hosting: Hosting) -> None:
    """Without `COMMERCE`, nothing is sold, wherever the instance runs."""
    assert checked_commerce_backend(configured, hosting) == JupiterCommerceBackend.NOOP


@pytest.mark.parametrize("hosting", list(Hosting))
def test_noop_is_fine_everywhere(hosting: Hosting) -> None:
    """Selling nothing is always allowed."""
    assert checked_commerce_backend("noop", hosting) == JupiterCommerceBackend.NOOP


@pytest.mark.parametrize("hosting", [Hosting.HOSTED_GLOBAL, Hosting.LOCAL])
def test_stripe_is_allowed_where_it_can_sell(hosting: Hosting) -> None:
    """Hosted sells, and a development instance can try it with test keys."""
    assert checked_commerce_backend("stripe", hosting) == JupiterCommerceBackend.STRIPE


def test_stripe_is_refused_on_a_self_hosted_instance() -> None:
    """A self-hosted instance can never sell, so it refuses to start."""
    with pytest.raises(Exception, match="not allowed on a self-hosted instance"):
        checked_commerce_backend("stripe", Hosting.SELF_HOSTED)


def test_something_that_is_not_a_backend_is_refused() -> None:
    """A typo is an error, not a quiet fallback."""
    with pytest.raises(Exception, match="Invalid COMMERCE 'paypal'"):
        checked_commerce_backend("paypal", Hosting.HOSTED_GLOBAL)


def _properties(commerce_backend: JupiterCommerceBackend) -> Any:
    return cast(
        Any,
        SimpleNamespace(
            commerce_backend=commerce_backend,
            hosting=Hosting.HOSTED_GLOBAL,
            env=Env.PRODUCTION,
        ),
    )


@pytest.mark.parametrize(
    ("commerce_backend", "allowed"),
    [(JupiterCommerceBackend.STRIPE, True), (JupiterCommerceBackend.NOOP, False)],
)
def test_commerce_use_cases_exist_only_with_stripe(
    commerce_backend: JupiterCommerceBackend, allowed: bool
) -> None:
    """`only_for_globally=[STRIPE]` offers a use case when selling is on."""
    assert (
        JupiterGlobalProperties.allows(
            _properties(commerce_backend), [JupiterCommerceBackend.STRIPE], None
        )
        is allowed
    )


@pytest.mark.parametrize(
    ("commerce_backend", "allowed"),
    [(JupiterCommerceBackend.STRIPE, False), (JupiterCommerceBackend.NOOP, True)],
)
def test_a_use_case_can_be_left_out_of_selling(
    commerce_backend: JupiterCommerceBackend, allowed: bool
) -> None:
    """`exclude_globally=[STRIPE]` does the opposite."""
    assert (
        JupiterGlobalProperties.allows(
            _properties(commerce_backend), None, [JupiterCommerceBackend.STRIPE]
        )
        is allowed
    )


_SIGNING_KEY_PEM = LicensePrivateKey.generate().the_pem


@pytest.mark.parametrize("configured", [None, ""])
def test_no_signing_key_set_means_no_signing_key(configured: str | None) -> None:
    """Self-hosted instances, and anyone without a key, have none."""
    assert (
        checked_license_signing_key(configured, configured, JupiterCommerceBackend.NOOP)
        is None
    )


@pytest.mark.parametrize("configured", [None, ""])
def test_selling_needs_a_signing_key(configured: str | None) -> None:
    """With `COMMERCE=stripe` licenses are issued, so a key is required."""
    with pytest.raises(Exception, match="required when COMMERCE=stripe"):
        checked_license_signing_key(
            configured, configured, JupiterCommerceBackend.STRIPE
        )


def test_selling_with_a_signing_key_is_fine() -> None:
    """The key is what makes selling possible."""
    assert (
        checked_license_signing_key(
            "dev-1", _SIGNING_KEY_PEM, JupiterCommerceBackend.STRIPE
        )
        is not None
    )


def test_a_signing_key_has_its_id_and_the_private_key() -> None:
    """The two it is configured by become one key."""
    checked = checked_license_signing_key(
        "dev-1", _SIGNING_KEY_PEM, JupiterCommerceBackend.NOOP
    )

    assert checked is not None
    assert checked.kid == LicenseKid("dev-1")
    assert checked.private_key.the_pem == _SIGNING_KEY_PEM.strip()


@pytest.mark.parametrize(
    ("kid", "pem"),
    [("dev-1", None), ("dev-1", ""), (None, _SIGNING_KEY_PEM)],
    # The key is made afresh on each run, so it cannot name a test: parallel
    # workers must collect the same names.
    ids=["no-key", "empty-key", "no-id"],
)
def test_the_id_and_the_key_come_together(kid: str | None, pem: str | None) -> None:
    """One without the other is a mistake that stops the process."""
    with pytest.raises(Exception, match="together or not at all"):
        checked_license_signing_key(kid, pem, JupiterCommerceBackend.NOOP)


def test_a_bad_signing_key_stops_the_process() -> None:
    """A key that is not Ed25519 is caught at startup, not at the first license."""
    with pytest.raises(Exception, match="not a valid PEM key"):
        checked_license_signing_key("dev-1", "not a key", JupiterCommerceBackend.NOOP)
