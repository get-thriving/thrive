"""Tests for the key that verifies licenses."""

import pytest
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.public_key import LicensePublicKey
from jupiter.core.licensing.testing.builders import rsa_pems
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_text_that_is_not_a_key_is_refused() -> None:
    """Anything that is not a PEM key is refused."""
    with pytest.raises(InputValidationError, match="not a valid PEM"):
        LicensePublicKey("not a key")


def test_a_key_that_is_not_ed25519_is_refused() -> None:
    """An RSA key is a real key, but not one we verify with."""
    _, public_pem = rsa_pems()

    with pytest.raises(InputValidationError, match="Ed25519"):
        LicensePublicKey(public_pem)


def test_is_stored_and_read_back() -> None:
    """As its PEM text."""
    public = LicensePrivateKey.generate().public_key()

    assert stored_and_read_back(public) == public
