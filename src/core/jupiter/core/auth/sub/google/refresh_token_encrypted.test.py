"""Tests for the encrypted Google refresh token."""

import pytest
from cryptography.fernet import Fernet, InvalidToken
from jupiter.core.auth.sub.google.refresh_token_encrypted import (
    GoogleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.google.refresh_token_plain import GoogleRefreshTokenPlain
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.realm.realm import EventStoreRealm, RealmDecodingError

_KEY = Fernet.generate_key().decode()


def test_a_token_is_encrypted_and_decrypted_with_the_key() -> None:
    """The encrypted token hides the plain one, and the key gets it back."""
    plain = GoogleRefreshTokenPlain("1//refresh")

    encrypted = GoogleRefreshTokenEncrypted.from_plain(plain, _KEY)

    assert "1//refresh" not in encrypted.token_encrypted
    assert encrypted.to_plain(_KEY) == plain


def test_another_key_cannot_decrypt_the_token() -> None:
    """Only the key it was encrypted with opens the token."""
    encrypted = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//refresh"), _KEY
    )

    with pytest.raises(InvalidToken):
        encrypted.to_plain(Fernet.generate_key().decode())


def test_the_database_keeps_the_encrypted_token() -> None:
    """The database stores the ciphertext, and reads it back."""
    encrypted = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//refresh"), _KEY
    )

    assert stored(encrypted) == encrypted.token_encrypted
    assert stored_and_read_back(encrypted) == encrypted


def test_the_database_must_hold_a_string() -> None:
    """Anything but a string is refused."""
    with pytest.raises(RealmDecodingError):
        read(GoogleRefreshTokenEncrypted, 12)


def test_the_event_store_never_sees_the_token() -> None:
    """A recorded mutation masks even the encrypted token."""
    encrypted = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//refresh"), _KEY
    )

    assert encoded_in(encrypted, EventStoreRealm) == "*" * 32
