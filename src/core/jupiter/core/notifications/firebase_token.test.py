"""Tests for the tokens of Android devices."""

import pytest
from jupiter.core.notifications.firebase_token import FirebaseToken
from jupiter.framework.errors import InputValidationError


def test_a_token_stays_as_it_is() -> None:
    """Capitals count in this one."""
    token = f"dQw4w9WgXcQ:APA91b{'H-_x' * 33}"

    assert FirebaseToken.from_raw(token).the_token == token


@pytest.mark.parametrize("raw", ["", "short", "a" * 2049, f"{'a' * 40} b", "{}" * 20])
def test_what_is_no_token_is_refused(raw: str) -> None:
    """Too short, too long, or with what a token never has."""
    with pytest.raises(InputValidationError):
        FirebaseToken.from_raw(raw)


def test_it_is_not_shown() -> None:
    """In a log, say."""
    token = FirebaseToken.from_raw("a" * 40)

    assert repr(token) == 'FirebaseToken("****************")'
    assert str(token) == "****************"
