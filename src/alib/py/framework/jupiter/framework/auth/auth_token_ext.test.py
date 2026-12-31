"""Tests for the externally facing auth token."""

import pytest
from jupiter.framework.auth.auth_token_ext import (
    AuthTokenExt,
    AuthTokenExtDatabaseDecoder,
    AuthTokenExtDatabaseEncoder,
)
from jupiter.framework.realm.realm import RealmDecodingError


def test_the_database_codecs_round_trip() -> None:
    """The token is stored as its text."""
    value = AuthTokenExt("aaa.bbb.ccc")

    encoded = AuthTokenExtDatabaseEncoder().encode(value)

    assert encoded == "aaa.bbb.ccc"
    assert AuthTokenExtDatabaseDecoder().decode(encoded) == value


def test_the_database_decoder_rejects_what_is_not_text() -> None:
    """A number is not a token."""
    with pytest.raises(RealmDecodingError):
        AuthTokenExtDatabaseDecoder().decode(3)
