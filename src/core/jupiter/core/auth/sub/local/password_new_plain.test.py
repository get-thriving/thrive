"""Tests for a new password a user chooses."""

import pytest
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import CliRealm, EventStoreRealm, Realm, WebRealm


@pytest.mark.parametrize("raw", ["0123456789", "correct-horse-battery-staple"])
def test_a_new_password_is_ten_characters_or_more(raw: str) -> None:
    """Without spaces."""
    assert PasswordNewPlain.from_raw(raw).password_raw == raw


@pytest.mark.parametrize(
    "raw", ["", "012345678", "with spaces in it", "tab\there-is-long"]
)
def test_a_short_password_or_one_with_spaces_is_refused(raw: str) -> None:
    """Under ten characters, or with any white space."""
    with pytest.raises(InputValidationError):
        PasswordNewPlain.from_raw(raw)


@pytest.mark.parametrize("realm", [WebRealm, CliRealm])
def test_a_new_password_is_checked_as_it_comes_in(realm: type[Realm]) -> None:
    """From the web or the command line."""
    assert decoded_in(PasswordNewPlain, "0123456789", realm) == PasswordNewPlain(
        "0123456789"
    )
    with pytest.raises(InputValidationError):
        decoded_in(PasswordNewPlain, "short", realm)
    with pytest.raises(InputValidationError):
        decoded_in(PasswordNewPlain, 12, realm)


def test_a_new_password_is_never_written_to_the_event_store() -> None:
    """Only stars are."""
    encoded = encoded_in(PasswordNewPlain("0123456789"), EventStoreRealm)

    assert "0123456789" not in str(encoded)
