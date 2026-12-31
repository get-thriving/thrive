"""Tests for the Apple auth code."""

import pytest
from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.realm.realm import (
    EventStoreRealm,
    RealmDecodingError,
    WebRealm,
)


def test_a_code_goes_through_the_web_unchanged() -> None:
    """The web gets the code as it is, and reads it back."""
    code = AppleAuthCode("4/0AbCdEf")

    assert encoded_in(code, WebRealm) == "4/0AbCdEf"
    assert decoded_in(AppleAuthCode, "4/0AbCdEf", WebRealm) == code


@pytest.mark.parametrize("raw", ["", 12, None])
def test_a_code_must_be_a_non_empty_string(raw: object) -> None:
    """An empty code, or one that isn't a string, is refused."""
    with pytest.raises(RealmDecodingError):
        decoded_in(AppleAuthCode, raw, WebRealm)  # type: ignore[arg-type]


def test_the_event_store_never_sees_the_code() -> None:
    """A recorded mutation masks the code."""
    assert encoded_in(AppleAuthCode("4/0AbCdEf"), EventStoreRealm) == "***********"
