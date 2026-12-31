"""Tests for the keys real licenses are signed with."""

from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.public_keys import PROD_PUBLIC_KEYS
from jupiter.core.licensing.testing.builders import DEV_LICENSE_KID


def test_the_first_production_key_is_always_trusted() -> None:
    """Old files must keep verifying, so prod-1 is never removed."""
    assert LicenseKid("prod-1") in PROD_PUBLIC_KEYS
    assert "BEGIN PUBLIC KEY" in str(PROD_PUBLIC_KEYS[LicenseKid("prod-1")])


def test_production_keys_are_named_for_production() -> None:
    """And the tests' development key is not among them."""
    assert all(str(kid).startswith("prod-") for kid in PROD_PUBLIC_KEYS)
    assert DEV_LICENSE_KID not in PROD_PUBLIC_KEYS
