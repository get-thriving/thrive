"""Tests for a password as a user types it to sign in."""

import pytest
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import CliRealm, EventStoreRealm, Realm, WebRealm


@pytest.mark.parametrize("realm", [WebRealm, CliRealm])
def test_any_password_comes_in_as_typed(realm: type[Realm]) -> None:
    """An old one may not meet today's rules, so none are checked."""
    assert decoded_in(PasswordPlain, "short", realm) == PasswordPlain("short")


@pytest.mark.parametrize("realm", [WebRealm, CliRealm])
def test_what_is_not_text_is_not_a_password(realm: type[Realm]) -> None:
    """From the web or the command line."""
    with pytest.raises(InputValidationError):
        decoded_in(PasswordPlain, 12, realm)


def test_a_password_is_never_written_to_the_event_store() -> None:
    """Only stars are."""
    assert "secret" not in str(encoded_in(PasswordPlain("secret"), EventStoreRealm))
