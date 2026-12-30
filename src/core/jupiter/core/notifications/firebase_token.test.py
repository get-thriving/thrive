"""Tests for the tokens of Android devices."""

import pytest
from jupiter.core.notifications.firebase_token import checked_firebase_token
from jupiter.framework.errors import InputValidationError


def test_a_token_stays_as_it_is() -> None:
    """Capitals count in this one."""
    token = f"dQw4w9WgXcQ:APA91b{'H-_x' * 33}"

    assert checked_firebase_token(token) == token


@pytest.mark.parametrize("raw", ["", "short", "a" * 2049, f"{'a' * 40} b", "{}" * 20])
def test_what_is_no_token_is_refused(raw: str) -> None:
    """Too short, too long, or with what a token never has."""
    with pytest.raises(InputValidationError):
        checked_firebase_token(raw)
