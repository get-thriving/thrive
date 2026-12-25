"""Tests for the key a deployment signs licenses with."""

from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.signing_key import LicenseSigningKey


def test_a_signing_key_pairs_a_key_id_with_a_private_key() -> None:
    """The id goes in the license's header; the private key signs it."""
    private_key = LicensePrivateKey.generate()

    signing_key = LicenseSigningKey(kid=LicenseKid("dev-1"), private_key=private_key)

    assert signing_key.kid == LicenseKid("dev-1")
    assert signing_key.private_key.public_key() == private_key.public_key()
