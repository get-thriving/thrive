"""Tests for the tokens of Apple devices."""

import pytest
from jupiter.core.notifications.apple_device_token import checked_apple_device_token
from jupiter.framework.errors import InputValidationError


def test_a_token_is_always_written_the_same_way() -> None:
    """The app gives it in capitals."""
    assert checked_apple_device_token("0A1B" * 16) == "0a1b" * 16


@pytest.mark.parametrize(
    "raw",
    ["", "0a1b", "0a1" * 21, "zz" * 32, "0a" * 101, f"{'0a' * 31}/.", "0a\n" * 32],
)
def test_what_is_no_token_is_refused(raw: str) -> None:
    """A path that would lead elsewhere above all."""
    with pytest.raises(InputValidationError):
        checked_apple_device_token(raw)
