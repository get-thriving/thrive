"""Tests for the keys that sign and verify licenses."""

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import (
    generate_private_key as rsa_generate_private_key,
)
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.public_key import LicensePublicKey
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
    """Anything that is not a PEM key is refused, private or public."""
    with pytest.raises(InputValidationError, match="not a valid PEM key"):
        LicensePrivateKey("not a key")
    with pytest.raises(InputValidationError, match="not a valid PEM"):
        LicensePublicKey("not a key")


def test_a_key_that_is_not_ed25519_is_refused() -> None:
    """An RSA key is a real key, but not one we sign or verify with."""
    rsa = rsa_generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = rsa.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    public_pem = (
        rsa.public_key()
        .public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode()
    )

    with pytest.raises(InputValidationError, match="Ed25519"):
        LicensePrivateKey(private_pem)
    with pytest.raises(InputValidationError, match="Ed25519"):
        LicensePublicKey(public_pem)
