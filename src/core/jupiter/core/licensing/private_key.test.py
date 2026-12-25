"""Tests for the key that signs licenses."""

import pytest
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.public_key import LicensePublicKey
from jupiter.core.licensing.testing.builders import rsa_pems
from jupiter.framework.errors import InputValidationError


def test_a_generated_key_is_a_valid_private_key() -> None:
    """Making one gives something that can be read back."""
    key = LicensePrivateKey.generate()

    assert LicensePrivateKey(key.the_pem) == key


def test_two_generated_keys_differ() -> None:
    """Every machine gets a key of its own."""
    assert LicensePrivateKey.generate() != LicensePrivateKey.generate()


def test_the_public_half_is_a_public_key_that_does_not_give_the_private_away() -> None:
    """Deriving it gives a valid public key, with nothing of the private one."""
    key = LicensePrivateKey.generate()

    public = key.public_key()

    assert LicensePublicKey(public.the_pem) == public
    assert public.the_pem.startswith("-----BEGIN PUBLIC KEY-----")
    assert "PRIVATE" not in public.the_pem
    assert key.public_key() == public


def test_a_private_key_never_shows_when_printed() -> None:
    """The secret is masked, in `str` and in `repr`."""
    key = LicensePrivateKey.generate()

    assert key.the_pem not in str(key)
    assert key.the_pem not in repr(key)


def test_text_that_is_not_a_key_is_refused() -> None:
    """Anything that is not a PEM key is refused."""
    with pytest.raises(InputValidationError, match="not a valid PEM key"):
        LicensePrivateKey("not a key")


def test_a_key_that_is_not_ed25519_is_refused() -> None:
    """An RSA key is a real key, but not one we sign with."""
    private_pem, _ = rsa_pems()

    with pytest.raises(InputValidationError, match="Ed25519"):
        LicensePrivateKey(private_pem)
